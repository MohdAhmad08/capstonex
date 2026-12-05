import math
from typing import Any
from pydantic import BaseModel, Field
from app.services.ai_orchestrator import ai_orchestrator
from app.schemas.project import ProjectGenerateRequest


class GeneratedProjectItem(BaseModel):
    title: str
    problem_statement: str
    proposed_solution: str
    target_users: str
    domain: str
    required_skills: list[str]
    technology_stack: list[str]
    difficulty: str
    estimated_duration_weeks: int
    resource_requirements: list[str]
    innovation_opportunities: list[str]
    research_direction: str
    risks: list[str]
    expected_outcome: str


class GeneratedProjectsPayload(BaseModel):
    projects: list[GeneratedProjectItem] = Field(min_length=1, max_length=5)


DEFAULT_EVALUATION_WEIGHTS: dict[str, float] = {
    "skill_match": 0.16,
    "feasibility": 0.14,
    "complexity": 0.08,
    "innovation_potential": 0.12,
    "impact": 0.12,
    "research_potential": 0.10,
    "resource_requirements": 0.08,
    "time_feasibility": 0.08,
    "demo_potential": 0.06,
    "risk": 0.06,
}


def _heuristic_project_candidates(req: ProjectGenerateRequest) -> dict[str, Any]:
    skills = req.skills or ["Python", "React", "TypeScript", "FastAPI", "PostgreSQL"]
    interests = req.interests or [req.domain]
    focus_interest = interests[0] if interests else req.domain
    dur = req.duration_weeks
    diff = req.difficulty
    resources = req.resources or ["University GitHub", "Local Compute", "PostgreSQL"]
    research = req.research_goals or f"Empirical evaluation and reproducible benchmarking in {req.domain}"

    blueprints = [
        {
            "title": f"Adaptive {req.domain} Telemetry & Decision Workbench",
            "problem_statement": (
                f"Engineering teams in {req.domain} struggle with fragmented telemetry, manual triage, "
                f"and delayed root-cause detection across {focus_interest} workflows."
            ),
            "proposed_solution": (
                f"Build a modular full-stack platform combining real-time event ingestion, "
                f"automated anomaly rules, and explainable diagnostics tailored to {focus_interest}."
            ),
            "target_users": f"{req.domain} engineers, QA leads, and academic lab researchers",
            "domain": req.domain,
            "required_skills": skills[:5],
            "technology_stack": list(dict.fromkeys(skills[:4] + ["PostgreSQL", "Docker", "REST API", "WebSockets"])),
            "difficulty": diff,
            "estimated_duration_weeks": dur,
            "resource_requirements": resources,
            "innovation_opportunities": [
                "Explainable rule + embedding hybrid triage instead of opaque black-box scoring",
                "Real-time WebSocket operational timeline with replayable audit snapshots",
            ],
            "research_direction": research,
            "risks": [
                "Scope creep in multi-source telemetry adapters",
                "Insufficient labeled anomaly data requiring explicit heuristic baselines",
            ],
            "expected_outcome": "Deployable web workbench with reproducible benchmark suite and documented API.",
        },
        {
            "title": f"Evidence-Grounded {focus_interest} Verification & Compliance Engine",
            "problem_statement": (
                f"Teams building {req.domain} systems lack automated validation against public literature, "
                f"security baselines, and reproducible acceptance criteria."
            ),
            "proposed_solution": (
                f"Design a multi-stage verification pipeline integrating semantic retrieval, "
                f"automated policy checks, and structured remediation tracking."
            ),
            "target_users": f"Engineering students, security reviewers, and {req.domain} practitioners",
            "domain": req.domain,
            "required_skills": list(dict.fromkeys(skills[:4] + ["Automated Testing", "Security Analysis"])),
            "technology_stack": list(dict.fromkeys(skills[:3] + ["FastAPI", "React", "pgvector", "Pytest"])),
            "difficulty": diff,
            "estimated_duration_weeks": dur,
            "resource_requirements": resources,
            "innovation_opportunities": [
                "Citation-traceable evidence linking with zero unverified claims",
                "Automated dependency and configuration posture tracking",
            ],
            "research_direction": f"Precision/recall evaluation of retrieval-assisted verification in {req.domain}",
            "risks": [
                "External API rate limits on public repositories and literature feeds",
                "Latency spikes during embedding indexing",
            ],
            "expected_outcome": "Interactive verification dashboard exporting signed audit & evidence reports.",
        },
        {
            "title": f"Collaborative {req.domain} Simulation & Risk-Aware Planner",
            "problem_statement": (
                f"Multi-developer capstone and engineering teams in {req.domain} routinely miss milestone "
                f"dependencies because task velocity and technical risks are tracked in silos."
            ),
            "proposed_solution": (
                f"Create a dependency-aware planning workspace linking repository activity, Kanban execution, "
                f"and rule-based schedule risk simulations."
            ),
            "target_users": "Capstone engineering squads, technical mentors, and faculty advisors",
            "domain": req.domain,
            "required_skills": list(dict.fromkeys(skills[:4] + ["System Design", "Data Visualization"])),
            "technology_stack": list(dict.fromkeys(skills[:3] + ["TypeScript", "PostgreSQL", "Recharts", "WebSockets"])),
            "difficulty": diff,
            "estimated_duration_weeks": max(8, dur),
            "resource_requirements": resources,
            "innovation_opportunities": [
                "Non-destructive adaptive roadmap proposals requiring explicit human approval",
                "Transparent rule-based risk attribution over historical velocity snapshots",
            ],
            "research_direction": f"Evaluating schedule-slippage early warning indicators in {req.team_size}-person teams",
            "risks": [
                "Over-reliance on proxy metrics such as raw commit counts",
                "Team adoption friction if task updates feel heavyweight",
            ],
            "expected_outcome": "Multi-role workspace with live Kanban, risk telemetry, and mentor sign-off flow.",
        },
        {
            "title": f"Privacy-Preserving Edge & Cloud {focus_interest} Pipeline",
            "problem_statement": (
                f"Organizations adopting {focus_interest} solutions face data leakage, high inference latency, "
                f"and strict compliance constraints."
            ),
            "proposed_solution": (
                f"Implement a local-first preprocessing gateway paired with role-scoped cloud analytics "
                f"and automated PII redaction."
            ),
            "target_users": f"Healthcare, fintech, or campus {req.domain} builders",
            "domain": req.domain,
            "required_skills": list(dict.fromkeys(skills[:4] + ["API Security", "Data Pipelines"])),
            "technology_stack": list(dict.fromkeys(skills[:3] + ["Python", "Docker", "Argon2", "JWT"])),
            "difficulty": "Advanced" if diff == "Advanced" else diff,
            "estimated_duration_weeks": dur,
            "resource_requirements": resources,
            "innovation_opportunities": [
                "Deterministic redaction audit trail before external API dispatch",
                "Configurable privacy-utility trade-off benchmarks",
            ],
            "research_direction": "Benchmarking latency vs. redaction accuracy in constrained academic environments",
            "risks": [
                "False negatives in domain-specific sensitive entity detection",
                "Complex setup across local and containerized services",
            ],
            "expected_outcome": "Hardened gateway service, benchmark dataset report, and admin audit interface.",
        },
        {
            "title": f"Modular Benchmark Suite for {req.domain} Systems",
            "problem_statement": (
                f"Comparing competing architectures in {req.domain} is subjective without standardized "
                f"multi-criteria scoring and reproducible test harnesses."
            ),
            "proposed_solution": (
                f"Build an automated benchmarking harness with configurable weighted scoring rubrics, "
                f"regression tracking, and interactive side-by-side visualizations."
            ),
            "target_users": f"Graduate/undergraduate researchers and {req.domain} engineering teams",
            "domain": req.domain,
            "required_skills": list(dict.fromkeys(skills[:4] + ["Statistical Evaluation", "CI/CD"])),
            "technology_stack": list(dict.fromkeys(skills[:3] + ["FastAPI", "React", "Pytest", "GitHub Actions"])),
            "difficulty": diff,
            "estimated_duration_weeks": dur,
            "resource_requirements": resources,
            "innovation_opportunities": [
                "Separation of deterministic heuristics from empirical benchmark results",
                "Versioned experiment snapshots with exportable comparison matrices",
            ],
            "research_direction": f"Multi-objective trade-off analysis for {req.domain} architectures",
            "risks": [
                "Designing fair evaluation weights without introducing bias",
                "Benchmark execution time inside CI runners",
            ],
            "expected_outcome": "Reproducible benchmark platform with CI integration and visual trade-off charts.",
        },
    ]

    return {"projects": blueprints[: req.count]}


def generate_project_candidates(req: ProjectGenerateRequest) -> tuple[list[dict[str, Any]], str, str | None]:
    system_prompt = (
        "You are an academic engineering capstone architect. Generate personalized, technically concrete, "
        "implementable capstone project proposals. Return strictly valid JSON matching: "
        "{'projects': [{'title', 'problem_statement', 'proposed_solution', 'target_users', 'domain', "
        "'required_skills': [...], 'technology_stack': [...], 'difficulty', 'estimated_duration_weeks': int, "
        "'resource_requirements': [...], 'innovation_opportunities': [...], 'research_direction', 'risks': [...], "
        "'expected_outcome'}]}."
    )
    user_prompt = (
        f"Generate {req.count} distinct capstone projects for:\n"
        f"- Skills: {req.skills}\n"
        f"- Interests: {req.interests}\n"
        f"- Team size: {req.team_size}\n"
        f"- Duration: {req.duration_weeks} weeks\n"
        f"- Budget: {req.budget}\n"
        f"- Difficulty: {req.difficulty}\n"
        f"- Domain: {req.domain}\n"
        f"- Available resources: {req.resources}\n"
        f"- Research goals: {req.research_goals or 'Practical engineering + technical report'}\n"
    )
    validated, mode, error_note = ai_orchestrator.generate_structured(
        GeneratedProjectsPayload,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        fallback_fn=lambda: _heuristic_project_candidates(req),
    )
    return [item.model_dump() for item in validated.projects], mode, error_note


def evaluate_project_heuristically(
    project: Any,
    student_skills: list[str],
    team_size: int = 4,
    available_weeks: int = 16,
    custom_weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Transparent, explainable multi-criteria heuristic scoring engine.
    Explicitly marked as heuristic_weighted_rubric (not empirical ML).
    """
    weights = dict(DEFAULT_EVALUATION_WEIGHTS)
    if custom_weights:
        for k, v in custom_weights.items():
            if k in weights and isinstance(v, (int, float)) and v >= 0:
                weights[k] = float(v)
    weight_sum = sum(weights.values()) or 1.0
    normalized_weights = {k: round(v / weight_sum, 4) for k, v in weights.items()}

    req_skills = {s.strip().lower() for s in (project.required_skills or []) if s.strip()}
    user_skill_set = {s.strip().lower() for s in student_skills if s.strip()}
    if req_skills:
        overlap = len(req_skills & user_skill_set)
        skill_match = round(min(100.0, 35.0 + (overlap / len(req_skills)) * 65.0), 1)
    else:
        skill_match = 70.0

    est_weeks = max(4, int(project.estimated_duration_weeks or 16))
    time_ratio = available_weeks / est_weeks
    time_feasibility = round(min(100.0, max(35.0, time_ratio * 82.0)), 1)

    stack_len = len(project.technology_stack or [])
    diff = (project.difficulty or "Intermediate").lower()
    diff_complexity = {"beginner": 55.0, "intermediate": 78.0, "advanced": 90.0}.get(diff, 75.0)
    complexity_score = round(min(96.0, diff_complexity + min(8.0, stack_len * 1.2)), 1)

    feasibility = round(min(95.0, (skill_match * 0.45 + time_feasibility * 0.35 + (100 - max(0, stack_len - 5) * 4) * 0.20)), 1)
    innovation_count = len(project.innovation_opportunities or [])
    innovation_potential = round(min(95.0, 62.0 + innovation_count * 10.0 + (6.0 if project.research_direction else 0.0)), 1)
    impact = round(min(94.0, 68.0 + (12.0 if len(project.problem_statement or "") > 60 else 5.0) + (8.0 if project.expected_outcome else 0.0)), 1)
    research_potential = round(min(95.0, 58.0 + (24.0 if project.research_direction else 6.0) + innovation_count * 4.0), 1)

    res_count = len(project.resource_requirements or [])
    resource_score = round(max(45.0, 92.0 - max(0, res_count - 3) * 6.0), 1)
    demo_potential = round(min(95.0, 72.0 + (10.0 if any(t.lower() in {"react", "vite", "streamlit", "dashboard", "api", "websockets"} for t in (project.technology_stack or [])) else 4.0) + min(8.0, team_size * 2.0)), 1)

    risk_count = len(project.risks or [])
    risk_health = round(max(40.0, 88.0 - risk_count * 7.5 - (8.0 if diff == "advanced" and team_size < 3 else 0.0)), 1)

    criterion_scores = {
        "skill_match": skill_match,
        "feasibility": feasibility,
        "complexity": complexity_score,
        "innovation_potential": innovation_potential,
        "impact": impact,
        "research_potential": research_potential,
        "resource_requirements": resource_score,
        "time_feasibility": time_feasibility,
        "demo_potential": demo_potential,
        "risk": risk_health,
    }

    overall_score = round(
        sum(criterion_scores[k] * normalized_weights[k] for k in normalized_weights),
        2,
    )

    explanations = {
        "skill_match": f"Matched {len(req_skills & user_skill_set)}/{max(1, len(req_skills))} required skills against student profile.",
        "feasibility": f"Composite estimate across skill coverage ({skill_match}), timeline ratio ({time_ratio:.2f}x), and stack breadth ({stack_len} technologies).",
        "complexity": f"Based on '{project.difficulty}' difficulty tier and {stack_len} stack components.",
        "innovation_potential": f"Derived from {innovation_count} documented differentiation opportunities and research alignment.",
        "impact": "Evaluated from problem specificity, target user clarity, and concrete deliverable outcome.",
        "research_potential": "Assesses presence of testable research questions and experimental evaluation direction.",
        "resource_requirements": f"Higher score indicates lower barrier ({res_count} listed resource dependencies).",
        "time_feasibility": f"Compares {available_weeks} available weeks against {est_weeks} estimated weeks.",
        "demo_potential": "Evaluates interactive user-facing deliverables suitable for capstone defense demos.",
        "risk": f"Inverse risk score reflecting {risk_count} identified technical/schedule risks and team capacity ({team_size} members).",
    }

    evidence_summary = [
        f"Student skills provided: {', '.join(student_skills[:8]) if student_skills else 'None specified'}",
        f"Project duration estimate: {est_weeks} weeks vs. {available_weeks} available weeks",
        f"Identified risk items: {risk_count}",
    ]
    confidence = 0.78 if student_skills and project.required_skills else 0.58
    limitations = [
        "Scores are computed via a transparent heuristic weighted rubric, NOT an empirically trained ML predictor.",
        "Actual implementation velocity depends on team coordination, mentor responsiveness, and external API stability.",
    ]

    return {
        "overall_score": overall_score,
        "weights": normalized_weights,
        "criterion_scores": criterion_scores,
        "explanations": explanations,
        "evidence_summary": evidence_summary,
        "confidence": confidence,
        "limitations": limitations,
        "scoring_method": "heuristic_weighted_rubric",
    }


def build_project_architecture(project: Any) -> tuple[dict[str, Any], str]:
    stack_str = ", ".join(project.technology_stack or ["React", "TypeScript", "FastAPI", "PostgreSQL"])
    title = project.title

    def _fallback() -> dict[str, Any]:
        system_arch = (
            f"{title} follows a modular monolithic client-server architecture: a React + TypeScript SPA communicates "
            f"over HTTPS REST and WebSockets with a FastAPI API Gateway, backed by modular Application Services, "
            f"AI/Analytics Engines, and PostgreSQL persistence ({stack_str})."
        )
        mermaid_system = f"""flowchart TD
    Client["React + TypeScript SPA"] -->|HTTPS REST / JWT| API["FastAPI API Layer"]
    Client -->|WSS Realtime| WS["WebSocket Manager"]
    API --> Auth["RBAC & Argon2 Auth"]
    API --> Core["Project & Team Services"]
    API --> AI["AI & Intelligence Engine"]
    API --> Sec["Security & Risk Analyzers"]
    Core --> DB[("PostgreSQL Database")]
    AI --> Ext["External Evidence APIs"]"""

        mermaid_dataflow = f"""sequenceDiagram
    participant U as Student / Mentor
    participant FE as Frontend Workspace
    participant API as FastAPI Backend
    participant SVC as Intelligence Service
    participant DB as PostgreSQL
    U->>FE: Trigger Action on {title[:28]}
    FE->>API: Authenticated Request (JWT)
    API->>SVC: Validate & Orchestrate Domain Logic
    SVC->>DB: Persist Entities & Audit Log
    DB-->>SVC: Committed Record
    SVC-->>API: Typed Pydantic Response
    API-->>FE: JSON + WebSocket Broadcast"""

        mermaid_erd = """erDiagram
    USERS ||--o{ PROJECTS : owns
    TEAMS ||--o{ TEAM_MEMBERS : includes
    PROJECTS ||--o{ MILESTONES : defines
    PROJECTS ||--o{ TASKS : tracks
    PROJECTS ||--o{ SECURITY_ASSESSMENTS : audits
    PROJECTS ||--o{ EVIDENCE_ITEMS : validates"""

        return {
            "system_architecture": system_arch,
            "component_architecture": {
                "frontend_spa": "UI routing, TanStack Query cache, Zod validation, interactive charts",
                "api_gateway": "FastAPI versioned /api/v1 routers, rate limiting, security headers",
                "domain_services": "Project lifecycle, evaluation, roadmap adaptation, team collaboration",
                "intelligence_engine": "LLM abstraction, semantic similarity, risk & security assessment",
                "persistence_layer": "PostgreSQL + SQLAlchemy ORM + Alembic schema migrations",
            },
            "frontend_architecture": "Feature-sliced React + TypeScript SPA using Tailwind CSS, TanStack Query for server state, React Hook Form + Zod for validation, and Recharts/Mermaid for visual analytics.",
            "backend_architecture": "Layered FastAPI modular monolith separating API routers, Pydantic schemas, domain services, and SQLAlchemy repositories with strict RBAC dependencies.",
            "database_design": f"Normalized relational schema with UUID primary keys, foreign key constraints, soft-delete flags, JSONB/JSON metadata fields, and audit logs tailored for {title}.",
            "api_structure": [
                {"method": "POST", "path": "/api/v1/auth/login", "purpose": "JWT + Refresh token authentication"},
                {"method": "POST", "path": "/api/v1/projects/generate", "purpose": "Structured capstone proposal generation"},
                {"method": "POST", "path": "/api/v1/projects/evidence", "purpose": "External literature & GitHub validation"},
                {"method": "POST", "path": "/api/v1/security/scan", "purpose": "Threat & vulnerability assessment"},
                {"method": "WS", "path": "/api/v1/ws/{project_id}", "purpose": "Live task, milestone, and feedback updates"},
            ],
            "data_flow": "Client actions pass JWT validation -> RBAC guard -> Pydantic schema validation -> Service orchestration -> Database transaction -> Audit log + WebSocket event emission.",
            "ai_pipeline": "Profile/project context assembly -> Provider abstraction (Gemini/OpenAI or explicit heuristic fallback) -> Pydantic output validation -> Persistence with generation_mode provenance.",
            "deployment_architecture": "Containerized via Docker & Docker Compose (Frontend container, FastAPI Uvicorn backend, PostgreSQL/pgvector database) with GitHub Actions CI.",
            "security_architecture": "Argon2id password hashing, short-lived JWT access tokens + rotating refresh tokens, server-side RBAC, rate limiting, CORS allowlist, security headers, and audit logging.",
            "mermaid_diagrams": {
                "system": mermaid_system,
                "data_flow": mermaid_dataflow,
                "erd": mermaid_erd,
            },
        }

    return _fallback(), "heuristic_structured_synthesis"


def build_project_mvp(project: Any, team_size: int = 4, budget: str = "Free / Open Source") -> tuple[dict[str, Any], str]:
    dur = int(project.estimated_duration_weeks or 16)
    stack = project.technology_stack or ["React", "FastAPI", "PostgreSQL"]

    must_have = [
        {"feature": "Core Authentication & Role-Based Access", "rationale": "Mandatory security foundation for student/mentor workflows", "effort_weeks": 2},
        {"feature": f"Primary {project.domain} Workflow Engine", "rationale": "Delivers the core proposed solution end-to-end", "effort_weeks": max(3, dur // 4)},
        {"feature": "Persistent Data Model & REST API", "rationale": f"Backed by {', '.join(stack[:3])}", "effort_weeks": 2},
        {"feature": "Automated Test Suite & Demo Dataset", "rationale": "Required for reproducible academic evaluation", "effort_weeks": 2},
    ]
    should_have = [
        {"feature": "Interactive Analytics & Telemetry Dashboard", "rationale": "Demonstrates measurable system performance during defense", "effort_weeks": 2},
        {"feature": "GitHub Activity & CI/CD Integration", "rationale": "Tracks engineering velocity and code quality", "effort_weeks": 1},
    ]
    could_have = [
        {"feature": "Exportable PDF/Markdown Technical Dossier", "rationale": "Polishes final submission documentation", "effort_weeks": 1},
        {"feature": "Multi-Provider LLM Benchmarking Toggle", "rationale": "Supports comparative ablation experiments", "effort_weeks": 2},
    ]
    out_of_scope = [
        {"feature": "Multi-Region High-Availability Kubernetes Cluster", "rationale": f"Exceeds {budget} budget and {dur}-week academic timeline"},
        {"feature": "Native Mobile Apps (iOS/Android)", "rationale": f"Dilutes {team_size}-member team focus from core web deliverable"},
    ]

    return {
        "must_have": must_have,
        "should_have": should_have,
        "could_have": could_have,
        "out_of_scope": out_of_scope,
        "constraints_summary": {
            "team_size": team_size,
            "duration_weeks": dur,
            "budget": budget,
            "difficulty": project.difficulty,
        },
    }, "heuristic_structured_synthesis"


def build_project_roadmap(project: Any) -> list[dict[str, Any]]:
    total_weeks = max(8, min(32, int(project.estimated_duration_weeks or 16)))
    scale = total_weeks / 16.0

    def w(nominal: int) -> int:
        return max(1, min(total_weeks, round(nominal * scale)))

    tasks = [
        {
            "week_number": w(1),
            "milestone_title": "M1: Foundation & Validation",
            "title": "Finalize Problem Scope & Evidence Literature Audit",
            "description": f"Benchmark prior work for {project.title} and document differentiation criteria.",
            "dependencies": [],
            "estimated_hours": 14.0,
            "priority": "HIGH",
            "responsible_role": "Research & Product Lead",
            "deliverables": ["Evidence Report", "Approved Problem Charter"],
            "status": "PLANNED",
        },
        {
            "week_number": w(2),
            "milestone_title": "M1: Foundation & Validation",
            "title": "Design System Architecture, ERD & API Contracts",
            "description": "Define component boundaries, PostgreSQL schema, and OpenAPI endpoints.",
            "dependencies": ["Finalize Problem Scope & Evidence Literature Audit"],
            "estimated_hours": 16.0,
            "priority": "HIGH",
            "responsible_role": "System Architect",
            "deliverables": ["Architecture Diagrams", "Alembic Initial Migration"],
            "status": "PLANNED",
        },
        {
            "week_number": w(4),
            "milestone_title": "M2: Core Backend & Auth",
            "title": "Implement Authentication, RBAC & Core Domain APIs",
            "description": "Build Argon2/JWT auth, core CRUD services, and validation schemas.",
            "dependencies": ["Design System Architecture, ERD & API Contracts"],
            "estimated_hours": 24.0,
            "priority": "CRITICAL",
            "responsible_role": "Backend Engineer",
            "deliverables": ["Tested /api/v1 Endpoints", "RBAC Unit Tests"],
            "status": "PLANNED",
        },
        {
            "week_number": w(7),
            "milestone_title": "M3: AI & Domain Engine",
            "title": f"Build {project.domain} Core Processing & Evaluation Pipeline",
            "description": "Implement domain algorithms, structured AI orchestration, and fallback handling.",
            "dependencies": ["Implement Authentication, RBAC & Core Domain APIs"],
            "estimated_hours": 28.0,
            "priority": "CRITICAL",
            "responsible_role": "AI / Core Engineer",
            "deliverables": ["Core Engine Module", "Integration Benchmarks"],
            "status": "PLANNED",
        },
        {
            "week_number": w(10),
            "milestone_title": "M4: Frontend Workspace",
            "title": "Build Interactive UI, Dashboards & Realtime Collaboration",
            "description": "Connect React SPA to backend APIs and WebSockets with accessible dark UI.",
            "dependencies": ["Implement Authentication, RBAC & Core Domain APIs"],
            "estimated_hours": 26.0,
            "priority": "HIGH",
            "responsible_role": "Frontend Engineer",
            "deliverables": ["Functional Web App", "Component Tests"],
            "status": "PLANNED",
        },
        {
            "week_number": w(13),
            "milestone_title": "M5: Security & Verification",
            "title": "Execute Cybersecurity Assessment & End-to-End Tests",
            "description": "Run Bandit/dependency checks, fix findings, and verify Playwright E2E flows.",
            "dependencies": [
                f"Build {project.domain} Core Processing & Evaluation Pipeline",
                "Build Interactive UI, Dashboards & Realtime Collaboration",
            ],
            "estimated_hours": 20.0,
            "priority": "CRITICAL",
            "responsible_role": "Security & QA Lead",
            "deliverables": ["Security Audit Report", "Passing CI Pipeline"],
            "status": "PLANNED",
        },
        {
            "week_number": w(16),
            "milestone_title": "M6: Mentor Defense & Release",
            "title": "Faculty Review, Docker Packaging & Final Defense Demo",
            "description": "Address mentor feedback, finalize README/deployment, and rehearse live demo.",
            "dependencies": ["Execute Cybersecurity Assessment & End-to-End Tests"],
            "estimated_hours": 14.0,
            "priority": "HIGH",
            "responsible_role": "Team Lead",
            "deliverables": ["Docker Compose Release", "Capstone Defense Presentation"],
            "status": "PLANNED",
        },
    ]
    return tasks


def propose_adapted_roadmap(
    original_tasks: list[Any],
    delayed_milestones: list[Any],
    overdue_tasks_count: int,
    total_weeks: int,
) -> dict[str, Any]:
    """Dependency-aware adaptive roadmap proposal. Never overwrites original roadmap."""
    delay_shift = max(1, min(4, len(delayed_milestones) + (1 if overdue_tasks_count >= 3 else 0)))
    delayed_titles = {m.title for m in delayed_milestones}

    proposed_tasks: list[dict[str, Any]] = []
    affected_items: list[str] = []

    # Topological-like propagation: if a task is incomplete or depends on shifted tasks, shift it
    shifted_names: set[str] = set()
    for t in sorted(original_tasks, key=lambda x: x.week_number):
        depends_on_shifted = any(dep in shifted_names for dep in (t.dependencies or []))
        is_delayed_milestone = t.milestone_title in delayed_titles
        needs_shift = (t.status != "DONE") and (is_delayed_milestone or depends_on_shifted or overdue_tasks_count > 0)

        new_week = t.week_number
        if needs_shift and t.status != "DONE":
            new_week = min(total_weeks + 2, t.week_number + delay_shift)
            shifted_names.add(t.title)
            affected_items.append(f"'{t.title}' shifted from Week {t.week_number} → Week {new_week}")

        proposed_tasks.append(
            {
                "week_number": new_week,
                "milestone_title": t.milestone_title,
                "title": t.title,
                "description": t.description,
                "dependencies": t.dependencies or [],
                "estimated_hours": t.estimated_hours,
                "priority": "CRITICAL" if is_delayed_milestone else t.priority,
                "responsible_role": t.responsible_role,
                "deliverables": t.deliverables or [],
                "status": t.status,
            }
        )

    reason = (
        f"Detected {len(delayed_milestones)} delayed milestone(s) and {overdue_tasks_count} overdue task(s). "
        f"Proposed +{delay_shift} week dependency-aware adjustment across {len(affected_items)} incomplete task(s) "
        f"while preserving all DONE milestones."
    )
    return {
        "proposed_total_weeks": max(total_weeks, max((t["week_number"] for t in proposed_tasks), default=total_weeks)),
        "adaptation_reason": reason,
        "affected_items": affected_items,
        "proposed_tasks": proposed_tasks,
    }


def answer_as_ai_mentor(
    project: Any,
    question: str,
    topic: str,
    architecture: Any | None = None,
    mvp: Any | None = None,
    security_findings: list[Any] | None = None,
    evidence_items: list[Any] | None = None,
) -> tuple[str, list[dict[str, str]], str]:
    stack = ", ".join(project.technology_stack or [])
    arch_summary = architecture.system_architecture if architecture else "Architecture not yet generated."
    open_findings = [f for f in (security_findings or []) if f.remediation_status != "REMEDIATED"]
    refs: list[dict[str, str]] = [
        {"type": "project", "label": f"Project: {project.title} ({project.domain})"},
    ]
    if architecture:
        refs.append({"type": "architecture", "label": f"Architecture v{architecture.version}"})
    if open_findings:
        refs.append({"type": "security", "label": f"{len(open_findings)} open security finding(s)"})
    for ev in (evidence_items or [])[:3]:
        refs.append({"type": "evidence", "label": ev.title, "url": ev.url})

    system_prompt = (
        "You are the Capstonex AI Technical Mentor. Give concise, concrete, project-specific engineering guidance "
        "grounded strictly in the student's project context. Do not behave like a generic chatbot or invent citations."
    )
    user_prompt = (
        f"Project: {project.title}\nDomain: {project.domain}\nStack: {stack}\n"
        f"Problem: {project.problem_statement}\nSolution: {project.proposed_solution}\n"
        f"Architecture: {arch_summary}\nOpen Security Findings: {len(open_findings)}\n"
        f"Topic: {topic}\nStudent Question: {question}"
    )

    def _fallback() -> str:
        mvp_count = len(mvp.must_have) if mvp else 0
        lines = [
            f"### Technical Guidance for **{project.title}** (`{topic}`)",
            f"**Context Anchors:** Domain `{project.domain}` | Stack `{stack or 'Unspecified'}` | MVP Must-Haves: `{mvp_count}` | Open Security Issues: `{len(open_findings)}`.",
            "",
        ]
        t_low = topic.lower()
        q_low = question.lower()
        if "security" in t_low or "auth" in q_low or "xss" in q_low or "sql" in q_low:
            lines.append("**Recommended Security Actions:**")
            lines.append("- Enforce server-side RBAC on every project/team route via dependency guards, never relying solely on frontend route hiding.")
            lines.append("- Use parameterized SQLAlchemy queries and Argon2id password hashing with rotating refresh tokens.")
            if open_findings:
                lines.append(f"- Prioritize remediating **{open_findings[0].issue}** (`{open_findings[0].severity}`) in `{open_findings[0].affected_component}`.")
        elif "database" in t_low or "schema" in q_low or "erd" in q_low or "db" in q_low:
            lines.append("**Database & Schema Guidance:**")
            lines.append("- Use UUID primary keys, explicit foreign keys with `ON DELETE CASCADE` for child artifacts, and composite indexes on `(project_id, status)` / `(created_at)`.")
            lines.append("- Manage all schema evolutions via Alembic migrations rather than `create_all()` in production.")
        elif "test" in t_low or "debug" in q_low or "ci" in q_low:
            lines.append("**Testing & Verification Strategy:**")
            lines.append("- Isolate unit tests from external APIs using dependency overrides and test RBAC denial paths (`401`/`403`) explicitly.")
            lines.append("- Validate critical end-to-end paths: Register -> Profile -> Discovery -> Evaluate -> Select -> Roadmap -> Kanban -> Security Scan.")
        elif "research" in t_low or "paper" in q_low or "novel" in q_low:
            lines.append("**Research & Differentiation Strategy:**")
            lines.append(f"- Ground your evaluation metrics against retrieved evidence items ({len(evidence_items or [])} indexed) and state clear baselines + limitations.")
            lines.append(f"- Align experimental ablation studies with your research direction: *{project.research_direction or 'empirical system benchmarking'}*.")
        else:
            lines.append("**Architecture & Implementation Guidance:**")
            lines.append(f"- Keep `{project.domain}` business logic inside dedicated service modules separate from FastAPI route handlers.")
            lines.append(f"- Current architecture baseline: {arch_summary}")
            lines.append("- Ensure every external AI or API call validates output schemas with Pydantic and handles timeouts/rate limits gracefully.")
        return "\n".join(lines)

    answer, mode = ai_orchestrator.generate_text_response(system_prompt, user_prompt, _fallback)
    return answer, refs, mode
