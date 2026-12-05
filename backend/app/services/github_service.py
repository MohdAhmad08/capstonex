import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse
import httpx
from app.core.config import get_settings


def parse_github_repo_url(repo_url: str) -> tuple[str, str]:
    parsed = urlparse(repo_url.strip())
    if parsed.netloc not in ("github.com", "www.github.com"):
        raise ValueError("URL must be a valid github.com repository URL (e.g. https://github.com/owner/repo)")
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 2:
        raise ValueError("Repository URL must include both owner and repository name")
    owner = parts[0]
    repo = re.sub(r"\.git$", "", parts[1])
    return owner, repo


def _parse_iso_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def fetch_github_repository_snapshot(repo_url: str) -> dict[str, Any]:
    """Fetches public repository metadata, commits, PRs, issues, and branches from GitHub REST API.
    Respects repository visibility (never leaks private data) and handles offline/rate-limit cleanly.
    """
    owner, repo = parse_github_repo_url(repo_url)
    settings = get_settings()
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "Capstonex-AI-GitHub-Connector",
    }
    if settings.GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"

    api_base = f"https://api.github.com/repos/{owner}/{repo}"
    activities: list[dict[str, Any]] = []
    sync_status = "live_github_api"
    warning: str | None = None

    try:
        with httpx.Client(timeout=float(settings.EVIDENCE_HTTP_TIMEOUT_SECONDS)) as client:
            repo_resp = client.get(api_base, headers=headers)
            if repo_resp.status_code == 404:
                raise ValueError("Repository not found or is private without authorized access.")
            if repo_resp.status_code in (403, 429):
                raise RuntimeError("GitHub API rate limit reached.")
            repo_resp.raise_for_status()
            repo_data = repo_resp.json()

            if repo_data.get("private"):
                raise ValueError("Private repositories require explicit OAuth authorization and cannot be exposed publicly.")

            commits_resp = client.get(f"{api_base}/commits", params={"per_page": 8}, headers=headers)
            if commits_resp.status_code == 200:
                for c in commits_resp.json():
                    commit_info = c.get("commit", {})
                    author = (c.get("author") or {}).get("login") or (commit_info.get("author") or {}).get("name")
                    activities.append(
                        {
                            "activity_type": "COMMIT",
                            "external_id": c.get("sha", "")[:12],
                            "title": (commit_info.get("message") or "").splitlines()[0][:240],
                            "author_login": author,
                            "url": c.get("html_url"),
                            "occurred_at": _parse_iso_dt((commit_info.get("author") or {}).get("date")),
                            "raw_metadata": {"sha": c.get("sha")},
                        }
                    )

            prs_resp = client.get(f"{api_base}/pulls", params={"state": "all", "per_page": 6}, headers=headers)
            if prs_resp.status_code == 200:
                for pr in prs_resp.json():
                    activities.append(
                        {
                            "activity_type": "PULL_REQUEST",
                            "external_id": str(pr.get("number")),
                            "title": f"PR #{pr.get('number')}: {pr.get('title', '')}"[:240],
                            "author_login": (pr.get("user") or {}).get("login"),
                            "url": pr.get("html_url"),
                            "occurred_at": _parse_iso_dt(pr.get("updated_at")),
                            "raw_metadata": {"state": pr.get("state")},
                        }
                    )

            issues_resp = client.get(f"{api_base}/issues", params={"state": "open", "per_page": 6}, headers=headers)
            if issues_resp.status_code == 200:
                for iss in issues_resp.json():
                    if "pull_request" in iss:
                        continue
                    activities.append(
                        {
                            "activity_type": "ISSUE",
                            "external_id": str(iss.get("number")),
                            "title": f"Issue #{iss.get('number')}: {iss.get('title', '')}"[:240],
                            "author_login": (iss.get("user") or {}).get("login"),
                            "url": iss.get("html_url"),
                            "occurred_at": _parse_iso_dt(iss.get("updated_at")),
                            "raw_metadata": {"state": iss.get("state")},
                        }
                    )

            branches_resp = client.get(f"{api_base}/branches", params={"per_page": 8}, headers=headers)
            branches = [b.get("name") for b in branches_resp.json()] if branches_resp.status_code == 200 else []
            for b in branches:
                activities.append(
                    {
                        "activity_type": "BRANCH",
                        "external_id": b,
                        "title": f"Branch: {b}",
                        "author_login": None,
                        "url": f"https://github.com/{owner}/{repo}/tree/{b}",
                        "occurred_at": datetime.now(timezone.utc),
                        "raw_metadata": {"branch": b},
                    }
                )

            return {
                "repo_owner": owner,
                "repo_name": repo,
                "repo_url": repo_data.get("html_url", f"https://github.com/{owner}/{repo}"),
                "default_branch": repo_data.get("default_branch", "main"),
                "is_private": False,
                "stars_count": repo_data.get("stargazers_count", 0),
                "forks_count": repo_data.get("forks_count", 0),
                "open_issues_count": repo_data.get("open_issues_count", 0),
                "repo_metadata": {
                    "language": repo_data.get("language"),
                    "description": repo_data.get("description"),
                    "branches": branches,
                    "sync_status": sync_status,
                    "note": "Activity counts do not measure engineering contribution quality.",
                },
                "activities": activities,
                "last_synced_at": datetime.now(timezone.utc),
            }
    except ValueError:
        raise
    except Exception as exc:
        sync_status = "offline_or_rate_limited"
        warning = f"GitHub API unavailable ({exc}); saved connection metadata without fabricated commits."
        return {
            "repo_owner": owner,
            "repo_name": repo,
            "repo_url": f"https://github.com/{owner}/{repo}",
            "default_branch": "main",
            "is_private": False,
            "stars_count": 0,
            "forks_count": 0,
            "open_issues_count": 0,
            "repo_metadata": {
                "sync_status": sync_status,
                "warning": warning,
                "note": "Activity counts do not measure engineering contribution quality.",
            },
            "activities": [],
            "last_synced_at": datetime.now(timezone.utc),
        }
