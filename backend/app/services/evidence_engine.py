import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any
import httpx
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import get_settings


def _compute_tfidf_similarities(query_text: str, candidate_texts: list[str]) -> tuple[list[float], list[list[float]]]:
    if not candidate_texts:
        return [], []
    corpus = [query_text] + candidate_texts
    vectorizer = TfidfVectorizer(stop_words="english", max_features=128)
    matrix = vectorizer.fit_transform(corpus)
    sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten().tolist()
    vectors = matrix[1:].toarray().tolist()
    return [round(float(s), 4) for s in sims], [[round(float(x), 4) for x in vec[:32]] for vec in vectors]


def _extract_technologies(text: str) -> list[str]:
    known = [
        "Python", "React", "TypeScript", "JavaScript", "FastAPI", "Django", "Flask",
        "PostgreSQL", "MySQL", "MongoDB", "Redis", "Docker", "Kubernetes", "PyTorch",
        "TensorFlow", "Transformers", "LangChain", "GraphQL", "Next.js", "Tailwind",
        "WebSockets", "JWT", "OAuth", "pgvector", "FAISS",
    ]
    lower = text.lower()
    return [tech for tech in known if re.search(rf"\b{re.escape(tech.lower())}\b", lower)]


def _fetch_github_repos(query: str, timeout: float, token: str = "") -> tuple[list[dict[str, Any]], str]:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "Capstonex-AI-Evidence-Engine"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(
                "https://api.github.com/search/repositories",
                params={"q": query, "sort": "stars", "order": "desc", "per_page": 5},
                headers=headers,
            )
            if resp.status_code == 403 or resp.status_code == 429:
                return [], "rate_limited"
            resp.raise_for_status()
            items = resp.json().get("items", [])
            results = []
            for repo in items:
                desc = repo.get("description") or ""
                topics = repo.get("topics") or []
                lang = repo.get("language")
                techs = list(dict.fromkeys(([lang] if lang else []) + topics[:5] + _extract_technologies(desc)))
                results.append(
                    {
                        "source_name": "github",
                        "title": repo.get("full_name", repo.get("name", "Unknown Repository")),
                        "description": desc,
                        "url": repo.get("html_url", ""),
                        "publication_date": (repo.get("updated_at") or "")[:10] or None,
                        "repo_metadata": {
                            "stars": repo.get("stargazers_count", 0),
                            "forks": repo.get("forks_count", 0),
                            "language": lang,
                            "open_issues": repo.get("open_issues_count", 0),
                        },
                        "technologies": techs,
                    }
                )
            return results, "ok"
    except Exception as exc:
        return [], f"unavailable: {type(exc).__name__}"


def _fetch_openalex_works(query: str, timeout: float) -> tuple[list[dict[str, Any]], str]:
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(
                "https://api.openalex.org/works",
                params={"search": query, "per-page": 5},
                headers={"User-Agent": "Capstonex-AI-Research-Connector/1.0"},
            )
            if resp.status_code == 429:
                return [], "rate_limited"
            resp.raise_for_status()
            works = resp.json().get("results", [])
            results = []
            for w in works:
                title = w.get("display_name") or w.get("title") or "Untitled Work"
                doi_url = w.get("doi") or w.get("id") or ""
                inv_idx = w.get("abstract_inverted_index") or {}
                abstract = ""
                if isinstance(inv_idx, dict) and inv_idx:
                    pos_map = {}
                    for word, positions in inv_idx.items():
                        for p in positions:
                            pos_map[p] = word
                    abstract = " ".join(pos_map[k] for k in sorted(pos_map.keys()))[:600]
                results.append(
                    {
                        "source_name": "openalex",
                        "title": title,
                        "description": abstract or f"Cited by {w.get('cited_by_count', 0)} works.",
                        "url": doi_url,
                        "publication_date": str(w.get("publication_year") or ""),
                        "repo_metadata": {
                            "cited_by_count": w.get("cited_by_count", 0),
                            "type": w.get("type", "article"),
                        },
                        "technologies": _extract_technologies(f"{title} {abstract}"),
                    }
                )
            return results, "ok"
    except Exception as exc:
        return [], f"unavailable: {type(exc).__name__}"


def _fetch_arxiv_papers(query: str, timeout: float) -> tuple[list[dict[str, Any]], str]:
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(
                "https://export.arxiv.org/api/query",
                params={"search_query": f"all:{query}", "start": 0, "max_results": 5},
                headers={"User-Agent": "Capstonex-AI-Research-Connector/1.0"},
            )
            if resp.status_code == 429:
                return [], "rate_limited"
            resp.raise_for_status()
            root = ET.fromstring(resp.text)
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            results = []
            for entry in root.findall("atom:entry", ns):
                title = (entry.findtext("atom:title", default="", namespaces=ns) or "").strip().replace("\n", " ")
                summary = (entry.findtext("atom:summary", default="", namespaces=ns) or "").strip().replace("\n", " ")
                url = (entry.findtext("atom:id", default="", namespaces=ns) or "").strip()
                published = (entry.findtext("atom:published", default="", namespaces=ns) or "")[:10]
                if title and url:
                    results.append(
                        {
                            "source_name": "arxiv",
                            "title": title,
                            "description": summary[:600],
                            "url": url,
                            "publication_date": published or None,
                            "repo_metadata": {"source": "arXiv Preprint"},
                            "technologies": _extract_technologies(f"{title} {summary}"),
                        }
                    )
            return results, "ok"
    except Exception as exc:
        return [], f"unavailable: {type(exc).__name__}"


def _analyze_research_literature(items: list[dict[str, Any]], project: Any) -> dict[str, Any]:
    """Separates source-grounded findings from AI/heuristic-generated research suggestions."""
    scholarly = [it for it in items if it["source_name"] in ("openalex", "arxiv")]
    repos = [it for it in items if it["source_name"] == "github"]

    source_grounded_findings = []
    for it in scholarly[:5]:
        text = it.get("description") or ""
        source_grounded_findings.append(
            {
                "title": it["title"],
                "url": it["url"],
                "source": it["source_name"],
                "publication_date": it.get("publication_date"),
                "extracted_problem": text[:180] if text else "Abstract unavailable from external feed.",
                "extracted_technologies": it.get("technologies", []),
                "limitations_note": "Extracted directly from retrieved metadata/abstract; full-text PDF not parsed.",
            }
        )

    related_summary = (
        f"Retrieved {len(scholarly)} scholarly record(s) and {len(repos)} public GitHub repository record(s) "
        f"matching '{project.title}'."
        if items
        else "No external records were retrieved (external connectors unavailable or returned zero matches)."
    )

    ai_generated_suggestions = {
        "candidate_research_gaps": [
            f"End-to-end integration of {project.domain} workflows with measurable latency/security benchmarks",
            "Comparative ablation between lightweight heuristic rules and neural/LLM pipelines under resource constraints",
        ],
        "potential_research_questions": [
            f"RQ1: How does the proposed {project.title} architecture improve task accuracy or turnaround time compared to manual baselines?",
            f"RQ2: What trade-offs exist between model/algorithm complexity and deployment feasibility in {project.domain}?",
        ],
        "possible_contributions": [
            "Open, reproducible evaluation dataset/benchmark script with documented failure modes",
            "Modular reference architecture enforcing role-based security and auditability",
        ],
        "research_extension_ideas": [
            "Publish an empirical evaluation appendix comparing baseline vs. proposed system metrics",
            "Evaluate cross-domain transferability on a secondary dataset",
        ],
    }

    return {
        "related_work_summary": related_summary,
        "source_grounded_findings": source_grounded_findings,
        "ai_generated_suggestions": ai_generated_suggestions,
        "grounding_notice": "Source-grounded findings reflect only retrieved external records; research questions and extension ideas are AI/heuristic-generated suggestions.",
    }


def run_evidence_validation(project: Any, custom_query: str | None = None, sources: list[str] | None = None) -> dict[str, Any]:
    settings = get_settings()
    timeout = float(settings.EVIDENCE_HTTP_TIMEOUT_SECONDS)
    query = custom_query or f"{project.title} {project.domain}"
    requested_sources = set(sources or ["github", "openalex", "arxiv"])

    all_items: list[dict[str, Any]] = []
    connector_status: dict[str, str] = {}

    if "github" in requested_sources:
        gh_items, status = _fetch_github_repos(query, timeout, settings.GITHUB_TOKEN)
        connector_status["github"] = status
        all_items.extend(gh_items)

    if "openalex" in requested_sources:
        oa_items, status = _fetch_openalex_works(query, timeout)
        connector_status["openalex"] = status
        all_items.extend(oa_items)

    if "arxiv" in requested_sources:
        ax_items, status = _fetch_arxiv_papers(query, timeout)
        connector_status["arxiv"] = status
        all_items.extend(ax_items)

    project_text = f"{project.title}. {project.problem_statement}. {project.proposed_solution}. {' '.join(project.technology_stack or [])}"
    candidate_texts = [f"{it['title']}. {it.get('description') or ''}" for it in all_items]
    sims, vecs = _compute_tfidf_similarities(project_text, candidate_texts)

    now = datetime.now(timezone.utc)
    for idx, it in enumerate(all_items):
        it["similarity_score"] = sims[idx] if idx < len(sims) else 0.0
        it["embedding"] = vecs[idx] if idx < len(vecs) else []
        it["retrieved_at"] = now

    all_items.sort(key=lambda x: x["similarity_score"], reverse=True)

    max_sim = max((it["similarity_score"] for it in all_items), default=0.0)
    avg_sim = round(sum(it["similarity_score"] for it in all_items) / len(all_items), 4) if all_items else 0.0

    if not all_items:
        overlap_level = "UNKNOWN"
    elif max_sim >= 0.55:
        overlap_level = "HIGH"
    elif max_sim >= 0.25:
        overlap_level = "MODERATE"
    else:
        overlap_level = "LOW"

    existing_work = [
        {"title": it["title"], "source": it["source_name"], "url": it["url"], "similarity": it["similarity_score"], "retrieved_at": now.isoformat()}
        for it in all_items
        if it["source_name"] in ("openalex", "arxiv")
    ]
    similar_implementations = [
        {"title": it["title"], "url": it["url"], "stars": it["repo_metadata"].get("stars", 0), "similarity": it["similarity_score"], "retrieved_at": now.isoformat()}
        for it in all_items
        if it["source_name"] == "github"
    ]

    differentiation = [
        f"Combine {project.domain} execution tracking with explicit evidence/security validation rather than standalone scripts.",
        f"Target underserved academic/engineering constraints: {', '.join(project.innovation_opportunities or ['Explainable evaluation and auditability'])}.",
    ]
    research_opps = [
        "Benchmark precision, latency, and usability against the closest retrieved open-source baseline.",
        "Document failure modes and ablation results across domain inputs.",
    ]
    improvements = [
        "Define quantitative acceptance metrics early to differentiate from generic CRUD repositories.",
        "Add automated regression and security checks in CI to establish engineering rigor.",
    ]

    research_analysis = _analyze_research_literature(all_items, project)
    disclaimer = (
        "Evidence Validation reports only live retrieved public records (or connector unavailability when offline/rate-limited). "
        "Similarity scores do NOT guarantee novelty, academic originality, or legal patentability."
    )

    return {
        "items": all_items,
        "connector_status": connector_status,
        "max_similarity": round(max_sim, 4),
        "average_similarity": avg_sim,
        "overlap_level": overlap_level,
        "existing_work": existing_work,
        "similar_implementations": similar_implementations,
        "potential_differentiation": differentiation,
        "research_opportunities": research_opps,
        "suggested_improvements": improvements,
        "research_analysis": research_analysis,
        "disclaimer": disclaimer,
    }


def run_evidence_and_research_validation(
    project: Any,
    custom_query: str | None = None,
    sources: list[str] | None = None,
) -> dict[str, Any]:
    """Wrapper ensuring normalized connector_status dicts for v1 API responses."""
    res = run_evidence_validation(project=project, custom_query=custom_query, sources=sources)
    normalized_status: dict[str, dict[str, Any]] = {}
    for src, st in (res.get("connector_status") or {}).items():
        if isinstance(st, dict):
            normalized_status[src] = st
        else:
            count = sum(1 for item in res.get("items", []) if item.get("source_name") == src)
            normalized_status[src] = {"status": str(st), "count": count}
    res["connector_status"] = normalized_status
    return res

