from datetime import date, timedelta
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.user import Role, User, PlatformConfig
from app.models.profile import Skill, StudentProfile
from app.models.intelligence import EvidenceSource
from app.models.project import Project, ProjectArchitecture, ProjectMVP, Roadmap, RoadmapTask
from app.models.team import Team, TeamMember, Milestone, Task, MentorAssignment, Feedback, Notification
from app.services.project_intelligence import (
    evaluate_project_heuristically,
    build_project_architecture,
    build_project_mvp,
    build_project_roadmap,
)


ROLE_DEFINITIONS = [
    ("STUDENT", "Primary capstone student owner", ["projects:create", "projects:manage", "teams:manage", "security:scan"]),
    ("TEAM_MEMBER", "Collaborating team member", ["projects:view", "tasks:update", "teams:collaborate"]),
    ("FACULTY", "Academic faculty reviewer", ["projects:review", "milestones:approve", "feedback:create"]),
    ("MENTOR", "Industry or technical mentor", ["projects:review", "feedback:create", "guidance:provide"]),
    ("ADMIN", "Platform administrator", ["users:manage", "roles:manage", "platform:configure", "audit:view"]),
]

SEED_SKILLS = [
    ("Python", "Language"), ("TypeScript", "Language"), ("JavaScript", "Language"), ("Go", "Language"),
    ("React", "Framework"), ("FastAPI", "Framework"), ("Next.js", "Framework"), ("Tailwind CSS", "Framework"),
    ("PostgreSQL", "Database"), ("Redis", "Database"), ("pgvector", "Database"),
    ("PyTorch", "AI/ML"), ("LangChain", "AI/ML"), ("Sentence Transformers", "AI/ML"),
    ("Docker", "Cloud"), ("Kubernetes", "Cloud"), ("AWS", "Cloud"),
    ("OWASP", "Cybersecurity"), ("JWT/OAuth2", "Cybersecurity"), ("Bandit", "Cybersecurity"),
]

EVIDENCE_SOURCES = [
    ("github", "https://api.github.com", "code_repository"),
    ("openalex", "https://api.openalex.org", "scholarly_literature"),
    ("arxiv", "https://export.arxiv.org/api", "preprint_literature"),
]


def seed_reference_data(db: Session) -> dict[str, Role]:
    roles_map: dict[str, Role] = {}
    for name, desc, perms in ROLE_DEFINITIONS:
        role = db.query(Role).filter(Role.name == name).first()
        if not role:
            role = Role(name=name, description=desc, permissions=perms)
            db.add(role)
            db.flush()
        roles_map[name] = role

    for skill_name, category in SEED_SKILLS:
        if not db.query(Skill).filter(Skill.name == skill_name).first():
            db.add(Skill(name=skill_name, category=category))

    for src_name, base_url, src_type in EVIDENCE_SOURCES:
        if not db.query(EvidenceSource).filter(EvidenceSource.name == src_name).first():
            db.add(EvidenceSource(name=src_name, base_url=base_url, source_type=src_type, is_enabled=True))

    if not db.query(PlatformConfig).filter(PlatformConfig.key == "platform_settings").first():
        db.add(
            PlatformConfig(
                key="platform_settings",
                value={
                    "allow_registration": True,
                    "default_project_duration_weeks": 16,
                    "max_team_size": 6,
                    "evidence_sources_enabled": ["github", "openalex", "arxiv"],
                    "demo_mode_notice": "Sample data is clearly labeled [DEMO].",
                },
                description="Global Capstonex AI platform configuration",
            )
        )
    db.commit()
    return roles_map


def seed_demo_workspace(db: Session) -> None:
    """Seeds clearly labeled [DEMO] users and a sample capstone project if no users exist yet."""
    roles_map = seed_reference_data(db)
    if db.query(User).count() > 0:
        return

    demo_accounts = [
        ("student@capstonex.ai", "Aarav Sharma [DEMO Student]", "STUDENT", "DemoPass123!"),
        ("teammate@capstonex.ai", "Maya Patel [DEMO Teammate]", "TEAM_MEMBER", "DemoPass123!"),
        ("faculty@capstonex.ai", "Dr. Elena Vance [DEMO Faculty]", "FACULTY", "DemoPass123!"),
        ("mentor@capstonex.ai", "Marcus Chen [DEMO Mentor]", "MENTOR", "DemoPass123!"),
        ("admin@capstonex.ai", "Platform Admin [DEMO Admin]", "ADMIN", "DemoPass123!"),
    ]

    users: dict[str, User] = {}
    for email, full_name, role_name, pwd in demo_accounts:
        u = User(
            email=email,
            full_name=full_name,
            password_hash=hash_password(pwd),
            role=role_name,
            role_id=roles_map[role_name].id,
            is_active=True,
            is_verified=True,
        )
        db.add(u)
        db.flush()
        users[role_name] = u

    student = users["STUDENT"]
    teammate = users["TEAM_MEMBER"]
    faculty = users["FACULTY"]
    mentor = users["MENTOR"]

    profile = StudentProfile(
        user_id=student.id,
        university="National Institute of Technology [DEMO]",
        course="B.Tech",
        branch="Computer Science & Engineering",
        year="Final Year (4th)",
        bio="Focusing on secure full-stack AI engineering and distributed telemetry systems.",
        programming_languages=["Python", "TypeScript", "SQL"],
        frameworks=["FastAPI", "React", "Tailwind CSS"],
        databases=["PostgreSQL", "pgvector"],
        ai_ml_skills=["Sentence Transformers", "Scikit-learn", "LLM Orchestration"],
        cloud_skills=["Docker", "GitHub Actions"],
        cybersecurity_skills=["JWT/OAuth2", "OWASP", "Bandit"],
        interests=["Developer Productivity", "AppSec", "Explainable AI"],
        preferred_domain="AI & Cybersecurity",
        project_duration_weeks=16,
        team_size=4,
        budget_tier="Free / Open Source",
        available_resources=["University GPU Lab", "GitHub Student Pack", "Docker"],
        difficulty_preference="Intermediate",
        research_goals="Benchmark explainable risk & evidence pipelines for engineering teams.",
        career_goals="Backend & AI Systems Engineer",
        completion_percentage=100.0,
    )
    db.add(profile)

    team = Team(
        name="Sentinel Squad [DEMO]",
        description="Sample capstone team workspace demonstrating collaboration & Kanban tracking.",
        owner_id=student.id,
        invite_code="DEMO-CAPX-01",
    )
    db.add(team)
    db.flush()
    db.add(TeamMember(team_id=team.id, user_id=student.id, team_role="LEAD", status="ACTIVE"))
    db.add(TeamMember(team_id=team.id, user_id=teammate.id, team_role="BACKEND", status="ACTIVE"))

    project = Project(
        owner_id=student.id,
        team_id=team.id,
        title="[DEMO] Zero-Trust API Telemetry & Anomaly Workbench",
        problem_statement=(
            "Student and startup microservices often deploy FastAPI/Node APIs without unified rate-limit "
            "telemetry, RBAC drift auditing, or explainable anomaly alerts."
        ),
        proposed_solution=(
            "Build an adaptive telemetry gateway and web workbench that correlates endpoint error bursts, "
            "RBAC failures, and static security findings into an actionable dashboard."
        ),
        target_users="Engineering capstone teams and DevSecOps practitioners",
        domain="AI & Cybersecurity",
        required_skills=["Python", "TypeScript", "FastAPI", "React", "PostgreSQL", "OWASP"],
        technology_stack=["React", "TypeScript", "FastAPI", "PostgreSQL", "Docker", "WebSockets"],
        difficulty="Intermediate",
        estimated_duration_weeks=16,
        resource_requirements=["Local Docker", "PostgreSQL", "GitHub Public Repo"],
        innovation_opportunities=[
            "Combines transparent heuristic risk scoring with static security findings",
            "Live WebSocket event stream for incident triage",
        ],
        research_direction="Precision vs. false-positive rate of rule-based API anomaly detection",
        risks=["Alert fatigue under synthetic load", "Telemetry storage growth"],
        expected_outcome="Containerized workbench with CI security gates and reproducible benchmarks.",
        status="IN_PROGRESS",
        is_selected=True,
        generation_mode="demo_seed",
        generation_metadata={"is_demo": True},
    )
    db.add(project)
    db.flush()

    arch_data, arch_mode = build_project_architecture(project)
    db.add(ProjectArchitecture(project_id=project.id, version=1, generation_mode=arch_mode, **arch_data))

    mvp_data, mvp_mode = build_project_mvp(project, team_size=4, budget="Free / Open Source")
    db.add(ProjectMVP(project_id=project.id, generation_mode=mvp_mode, **mvp_data))

    roadmap = Roadmap(project_id=project.id, name="Primary 16-Week Plan [DEMO]", roadmap_type="ORIGINAL", total_weeks=16, is_active=True, is_approved=True)
    db.add(roadmap)
    db.flush()
    for rt in build_project_roadmap(project):
        db.add(RoadmapTask(roadmap_id=roadmap.id, **rt))

    today = date.today()
    m1 = Milestone(
        project_id=project.id,
        team_id=team.id,
        title="M1: Architecture & Evidence Charter",
        description="Complete literature review, ERD, and API specification.",
        due_date=today - timedelta(days=7),
        status="APPROVED",
        order_index=1,
        approved_by=faculty.id,
        approval_notes="Strong modular boundaries and clear threat model.",
    )
    m2 = Milestone(
        project_id=project.id,
        team_id=team.id,
        title="M2: Auth, RBAC & Core Telemetry Engine",
        description="Deliver JWT/Argon2 auth and core ingestion APIs.",
        due_date=today + timedelta(days=10),
        status="IN_PROGRESS",
        order_index=2,
    )
    db.add_all([m1, m2])
    db.flush()

    db.add_all([
        Task(project_id=project.id, team_id=team.id, milestone_id=m1.id, assignee_id=student.id, created_by=student.id, title="Finalize PostgreSQL ERD & Alembic Migrations", status="DONE", priority="HIGH", position=0, tags=["database", "architecture"]),
        Task(project_id=project.id, team_id=team.id, milestone_id=m2.id, assignee_id=teammate.id, created_by=student.id, title="Implement Argon2id & JWT Refresh Rotation", status="IN_PROGRESS", priority="CRITICAL", position=0, tags=["security", "auth"]),
        Task(project_id=project.id, team_id=team.id, milestone_id=m2.id, assignee_id=student.id, created_by=student.id, title="Build Live Telemetry Recharts Dashboard", status="REVIEW", priority="MEDIUM", position=0, tags=["frontend", "analytics"]),
        Task(project_id=project.id, team_id=team.id, milestone_id=m2.id, assignee_id=teammate.id, created_by=student.id, title="Add Pytest RBAC Denial Integration Tests", status="TODO", priority="HIGH", position=0, tags=["testing"]),
    ])

    db.add(MentorAssignment(project_id=project.id, mentor_id=faculty.id, assigned_by=student.id, mentor_role="FACULTY", status="ACTIVE"))
    db.add(MentorAssignment(project_id=project.id, mentor_id=mentor.id, assigned_by=student.id, mentor_role="MENTOR", status="ACTIVE"))
    db.add(Feedback(project_id=project.id, author_id=mentor.id, milestone_id=m1.id, category="ARCHITECTURE", rating=5, content="[DEMO] Solid separation between API routers and security engine. Ensure rate limits cover auth refresh.", is_resolved=False))
    db.add(Notification(user_id=student.id, title="Welcome to Capstonex AI [DEMO]", message="Your demo workspace is ready. Explore Discovery, Evidence, Architecture, Kanban, and Security.", category="SYSTEM", link="/dashboard"))
    db.commit()


def seed_demo_accounts(db: Session) -> dict[str, str]:
    """Idempotently creates clearly labeled demo accounts for local/dev evaluation."""
    roles_map = seed_reference_data(db)
    demo_users = [
        ("student.demo@capstonex.ai", "Aarav Sharma (Demo Student)", "DemoPass123!", "STUDENT"),
        ("member.demo@capstonex.ai", "Maya Lin (Demo Member)", "DemoPass123!", "TEAM_MEMBER"),
        ("faculty.demo@capstonex.ai", "Dr. Elena Vance (Demo Faculty)", "DemoPass123!", "FACULTY"),
        ("mentor.demo@capstonex.ai", "Marcus Chen (Demo Mentor)", "DemoPass123!", "MENTOR"),
        ("admin.demo@capstonex.ai", "Capstonex Admin (Demo)", "AdminPass123!", "ADMIN"),
    ]
    created: dict[str, str] = {}
    for email, full_name, pwd, role_name in demo_users:
        existing = db.query(User).filter(User.email == email).first()
        if not existing:
            user = User(
                email=email,
                full_name=full_name,
                password_hash=hash_password(pwd),
                role=role_name,
                role_id=roles_map[role_name].id if role_name in roles_map else None,
                is_active=True,
                is_verified=True,
            )
            db.add(user)
            db.flush()
            if role_name in ("STUDENT", "TEAM_MEMBER"):
                db.add(
                    StudentProfile(
                        user_id=user.id,
                        university="Capstonex Institute of Technology",
                        course="B.Tech",
                        branch="Computer Science & Engineering",
                        year="Final Year",
                        programming_languages=["Python", "TypeScript"],
                        frameworks=["React", "FastAPI"],
                        databases=["PostgreSQL"],
                        ai_ml_skills=["Sentence Transformers", "Scikit-learn"],
                        cloud_skills=["Docker"],
                        cybersecurity_skills=["JWT", "OWASP Top 10"],
                        interests=["AI Engineering", "AppSec"],
                        preferred_domain="AI & Software Engineering",
                        project_duration_weeks=16,
                        team_size=4,
                        budget_tier="Free / Open Source",
                        available_resources=["University GitHub", "Local Compute"],
                        difficulty_preference="Intermediate",
                        research_goals="Empirical system evaluation & benchmark reproducibility",
                        career_goals="Full-Stack AI Systems Engineer",
                        completion_percentage=95.0,
                    )
                )
        created[role_name] = email
    db.commit()
    return created
