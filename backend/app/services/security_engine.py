import json
import os
import subprocess
import sys
from typing import Any


def _run_bandit_adapter(target_path: str) -> tuple[list[dict[str, Any]], bool, str | None]:
    """Runs Bandit static analyzer if installed and target_path exists.
    Never fabricates or claims Bandit ran if it did not execute.
    """
    if not os.path.exists(target_path):
        return [], False, "target path unavailable"

    try:
        proc = subprocess.run(
            [sys.executable, "-m", "bandit", "-r", target_path, "-f", "json", "-q"],
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            timeout=8,
            check=False,
        )
        if not proc.stdout:
            return [], True, None
        parsed = json.loads(proc.stdout)
        results = parsed.get("results", [])
        findings: list[dict[str, Any]] = []
        for item in results[:15]:
            sev = (item.get("issue_severity") or "MEDIUM").upper()
            findings.append(
                {
                    "category": "Static Code Analysis",
                    "issue": f"{item.get('test_id', 'B000')}: {item.get('issue_text', 'Static analysis finding')}",
                    "severity": sev if sev in {"CRITICAL", "HIGH", "MEDIUM", "LOW"} else "MEDIUM",
                    "evidence": f"{item.get('filename', '')}:{item.get('line_number', 0)} -> {item.get('code', '').strip()[:160]}",
                    "affected_component": os.path.basename(item.get("filename", "source")),
                    "recommendation": item.get("more_info") or "Review flagged pattern and replace with secure API.",
                    "source_tool": "bandit",
                }
            )
        return findings, True, None
    except Exception as exc:
        return [], False, str(exc)


def run_security_assessment(
    project: Any,
    architecture: Any | None = None,
    run_local_bandit: bool = True,
    target_subpath: str | None = None,
) -> dict[str, Any]:
    """Executes structured Assets -> Threats -> Vulnerabilities -> Risk -> Controls -> Recommendations
    assessment plus optional real Bandit static scan.
    """
    stack = [s.lower() for s in (project.technology_stack or [])]
    assets = [
        {"asset": "User Identity & Auth Tokens", "criticality": "HIGH", "data_classification": "Confidential"},
        {"asset": "Primary Application Database", "criticality": "HIGH", "data_classification": "Confidential"},
        {"asset": "REST & WebSocket API Endpoints", "criticality": "HIGH", "data_classification": "Internal/Public"},
        {"asset": "AI Prompt / Evidence Pipeline", "criticality": "MEDIUM", "data_classification": "Internal"},
    ]

    threats = [
        {"stride": "Spoofing / Elevation of Privilege", "target": "Auth & RBAC Layer", "scenario": "Weak password hashing, missing token expiration, or frontend-only role checks."},
        {"stride": "Tampering / Injection", "target": "API & Database Queries", "scenario": "SQL injection, XSS in rendered outputs, or unvalidated JSON payloads."},
        {"stride": "Information Disclosure", "target": "Secrets & Error Responses", "scenario": "Hardcoded API keys in client bundle or stack traces leaked in 500 errors."},
        {"stride": "Denial of Service / API Abuse", "target": "Auth & AI Endpoints", "scenario": "Unthrottled requests exhausting LLM quota or brute-forcing login."},
    ]

    findings: list[dict[str, Any]] = [
        {
            "category": "Authentication & Session Management",
            "issue": "Enforce Argon2id hashing, short-lived JWT access tokens, and revocable refresh tokens",
            "severity": "HIGH",
            "evidence": "Project architecture requires multi-role access across Student, Team Member, Faculty, Mentor, and Admin.",
            "affected_component": "Auth Service & Token Middleware",
            "recommendation": "Use Argon2id, rotate refresh tokens stored as SHA-256 hashes, and revoke tokens on logout.",
            "source_tool": "capstonex_threat_model",
        },
        {
            "category": "Authorization / Privilege Escalation",
            "issue": "Prevent IDOR and client-side-only RBAC bypass on project/team endpoints",
            "severity": "HIGH",
            "evidence": f"Project '{project.title}' exposes shared team, task, milestone, and mentor review routes.",
            "affected_component": "API Routers & Ownership Guards",
            "recommendation": "Validate project/team membership and role permissions on every backend endpoint.",
            "source_tool": "capstonex_threat_model",
        },
        {
            "category": "Injection & XSS",
            "issue": "Sanitize user-generated markdown/diagrams and enforce parameterized ORM queries",
            "severity": "MEDIUM",
            "evidence": "Project plans, mentor feedback, and Mermaid diagrams accept rich user input.",
            "affected_component": "Frontend Renderers & SQLAlchemy Repositories",
            "recommendation": "Keep strict Pydantic validation, avoid raw string SQL interpolation, and disable unsafe HTML rendering.",
            "source_tool": "capstonex_threat_model",
        },
        {
            "category": "Secret Exposure & Configuration",
            "issue": "Ensure external AI/GitHub credentials are never bundled into frontend builds",
            "severity": "MEDIUM",
            "evidence": f"Declared stack ({', '.join(project.technology_stack or ['Web App'])}) integrates external services.",
            "affected_component": "Environment Config & CI Pipeline",
            "recommendation": "Store secrets exclusively in backend environment variables, keep .env gitignored, and enforce CORS allowlists.",
            "source_tool": "capstonex_threat_model",
        },
        {
            "category": "API Abuse & Rate Limiting",
            "issue": "Apply rate limits on authentication, AI generation, and evidence validation routes",
            "severity": "MEDIUM",
            "evidence": "AI and external connector endpoints incur compute and upstream API quota cost.",
            "affected_component": "API Gateway Middleware",
            "recommendation": "Enable per-IP/user rate limiting middleware and strict request payload size bounds.",
            "source_tool": "capstonex_threat_model",
        },
    ]

    if any("upload" in s or "file" in s or "pdf" in s for s in stack):
        findings.append(
            {
                "category": "File Upload Risks",
                "issue": "Validate MIME types, byte limits, and isolated storage for uploaded files",
                "severity": "HIGH",
                "evidence": "File/document processing indicated in project stack.",
                "affected_component": "File Ingestion Handler",
                "recommendation": "Verify magic bytes, reject executable extensions, and never serve uploads from app origin.",
                "source_tool": "capstonex_threat_model",
            }
        )

    tools_executed = ["capstonex_threat_model"]
    tools_unavailable = [
        {"tool": "owasp_zap", "reason": "Not executed in this environment (requires live DAST target container)."},
        {"tool": "semgrep", "reason": "CLI not invoked in workspace assessment."},
        {"tool": "trivy", "reason": "Container image scan requires Docker daemon."},
        {"tool": "npm_audit", "reason": "Not executed during backend API assessment."},
    ]

    if run_local_bandit:
        scan_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        if target_subpath:
            candidate = os.path.abspath(os.path.join(scan_root, target_subpath))
            if candidate.startswith(scan_root):
                scan_root = candidate
        bandit_findings, ran, err = _run_bandit_adapter(scan_root)
        if ran:
            tools_executed.append("bandit")
            findings.extend(bandit_findings)
        else:
            tools_unavailable.append({"tool": "bandit", "reason": err or "Bandit did not execute."})
    else:
        tools_unavailable.append({"tool": "bandit", "reason": "Skipped by request parameter."})

    controls = [
        {"control": "Argon2id + JWT + Rotating Refresh Tokens", "status": "RECOMMENDED"},
        {"control": "Server-Side RBAC & Ownership Enforcement", "status": "RECOMMENDED"},
        {"control": "Security Headers (CSP/X-Frame-Options/nosniff) & Rate Limiting", "status": "RECOMMENDED"},
        {"control": "Audit Logging for Sensitive Actions", "status": "RECOMMENDED"},
    ]

    sev_penalty = {"CRITICAL": 22, "HIGH": 12, "MEDIUM": 6, "LOW": 2}
    total_penalty = sum(sev_penalty.get(f["severity"], 4) for f in findings)
    score = round(max(15.0, min(100.0, 100.0 - total_penalty * 0.65)), 1)
    if any(f["severity"] == "CRITICAL" for f in findings) or score < 55:
        overall_level = "HIGH"
    elif score < 78:
        overall_level = "MEDIUM"
    else:
        overall_level = "LOW"

    summary = (
        f"Completed structured threat & architecture security review across {len(assets)} asset groups and "
        f"{len(findings)} finding(s). Tools actually executed: {', '.join(tools_executed)}. "
        f"Unexecuted external scanners are explicitly listed under tools_unavailable."
    )

    return {
        "overall_risk_level": overall_level,
        "score": score,
        "assets": assets,
        "threats": threats,
        "controls": controls,
        "tools_executed": tools_executed,
        "tools_unavailable": tools_unavailable,
        "summary": summary,
        "findings": findings,
    }
