from datetime import date, timedelta
from unittest.mock import patch


def _auth_headers(client, email: str, name: str, role: str = "STUDENT") -> tuple[dict, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "StrongPass123", "role": role},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data["user"]["id"]


def test_complete_capstone_acceptance_workflow(client):
    student_hdrs, student_id = _auth_headers(client, "flow.student@capstonex.ai", "Flow Student", "STUDENT")
    member_hdrs, _ = _auth_headers(client, "flow.member@capstonex.ai", "Flow Member", "TEAM_MEMBER")
    faculty_hdrs, _ = _auth_headers(client, "flow.faculty@capstonex.ai", "Dr. Flow Faculty", "FACULTY")

    # 1. Update Student Profile
    prof_resp = client.put(
        "/api/v1/profiles/me",
        headers=student_hdrs,
        json={
            "university": "Tech University",
            "course": "B.Tech",
            "branch": "CSE",
            "year": "4th Year",
            "programming_languages": ["Python", "TypeScript"],
            "frameworks": ["FastAPI", "React"],
            "databases": ["PostgreSQL"],
            "ai_ml_skills": ["NLP"],
            "interests": ["AppSec", "Developer Tools"],
            "preferred_domain": "AI & Security",
            "project_duration_weeks": 16,
            "team_size": 4,
            "research_goals": "Reproducible benchmark paper",
        },
    )
    assert prof_resp.status_code == 200
    assert prof_resp.json()["completion_percentage"] >= 90.0

    # 2. Generate Project Ideas (heuristic mode clearly labeled)
    gen_resp = client.post(
        "/api/v1/projects/generate",
        headers=student_hdrs,
        json={"domain": "AI & Security", "count": 3},
    )
    assert gen_resp.status_code == 200
    gen_data = gen_resp.json()
    assert len(gen_data["projects"]) == 3
    assert gen_data["generation_mode"] == "heuristic_structured_synthesis"
    p1_id = gen_data["projects"][0]["id"]
    p2_id = gen_data["projects"][1]["id"]

    # 3. Evaluate & Compare Projects
    eval_resp = client.post("/api/v1/projects/evaluate", headers=student_hdrs, json={"project_id": p1_id})
    assert eval_resp.status_code == 200
    assert eval_resp.json()["scoring_method"] == "heuristic_weighted_rubric"
    assert 0 <= eval_resp.json()["overall_score"] <= 100

    comp_resp = client.post(
        "/api/v1/projects/compare",
        headers=student_hdrs,
        json={"project_ids": [p1_id, p2_id]},
    )
    assert comp_resp.status_code == 200
    assert comp_resp.json()["recommended_project_id"] in (p1_id, p2_id)

    # 4. Select Project
    sel_resp = client.post(f"/api/v1/projects/{p1_id}/select", headers=student_hdrs)
    assert sel_resp.status_code == 200
    assert sel_resp.json()["is_selected"] is True

    # 5. Evidence Validation (mock external network calls for deterministic offline CI)
    fake_gh = (
        [{"source_name": "github", "title": "org/sec-bench", "description": "AI security telemetry", "url": "https://github.com/org/sec-bench", "publication_date": "2026-01-01", "repo_metadata": {"stars": 42}, "technologies": ["Python"]}],
        "ok",
    )
    fake_oa = (
        [{"source_name": "openalex", "title": "Automated AppSec Benchmarks", "description": "Empirical security evaluation", "url": "https://doi.org/10.1000/test", "publication_date": "2025", "repo_metadata": {"cited_by_count": 10}, "technologies": ["Security"]}],
        "ok",
    )
    with patch("app.services.evidence_engine._fetch_github_repos", return_value=fake_gh), \
         patch("app.services.evidence_engine._fetch_openalex_works", return_value=fake_oa), \
         patch("app.services.evidence_engine._fetch_arxiv_papers", return_value=([], "unavailable")):
        ev_resp = client.post(
            "/api/v1/projects/evidence",
            headers=student_hdrs,
            json={"project_id": p1_id, "sources": ["github", "openalex", "arxiv"]},
        )
    assert ev_resp.status_code == 200
    ev_data = ev_resp.json()
    assert len(ev_data["items"]) == 2
    assert "NOT guarantee novelty" in ev_data["disclaimer"]

    # 6. Architecture, MVP & Roadmap Generation
    arch_resp = client.post(f"/api/v1/projects/architecture?project_id={p1_id}", headers=student_hdrs)
    assert arch_resp.status_code == 200
    assert "flowchart" in arch_resp.json()["mermaid_diagrams"]["system"]

    mvp_resp = client.post(f"/api/v1/projects/mvp?project_id={p1_id}", headers=student_hdrs)
    assert mvp_resp.status_code == 200
    assert len(mvp_resp.json()["must_have"]) >= 3

    rm_resp = client.post(f"/api/v1/projects/roadmap?project_id={p1_id}", headers=student_hdrs)
    assert rm_resp.status_code == 200
    assert rm_resp.json()["roadmap_type"] == "ORIGINAL"
    orig_rm_id = rm_resp.json()["id"]

    # 7. AI Mentor Lab
    mentor_ai = client.post(
        "/api/v1/projects/mentor-ai",
        headers=student_hdrs,
        json={"project_id": p1_id, "question": "How should we enforce RBAC and database constraints?", "topic": "security"},
    )
    assert mentor_ai.status_code == 200
    assert "RBAC" in mentor_ai.json()["content"]

    # 8. Create Team, Invite Member, Join & Create Kanban Task
    team_resp = client.post(
        "/api/v1/teams",
        headers=student_hdrs,
        json={"name": "Capstonex Alpha", "project_id": p1_id},
    )
    assert team_resp.status_code == 201
    invite_code = team_resp.json()["invite_code"]

    join_resp = client.post(
        "/api/v1/teams/join",
        headers=member_hdrs,
        json={"invite_code": invite_code, "team_role": "BACKEND"},
    )
    assert join_resp.status_code == 200
    assert len(join_resp.json()["members"]) == 2

    overdue_date = (date.today() - timedelta(days=3)).isoformat()
    task_resp = client.post(
        "/api/v1/tasks",
        headers=member_hdrs,
        json={"project_id": p1_id, "title": "Build RBAC Tests", "priority": "HIGH", "due_date": overdue_date},
    )
    assert task_resp.status_code == 201
    task_id = task_resp.json()["id"]

    move_resp = client.patch(f"/api/v1/tasks/{task_id}", headers=member_hdrs, json={"status": "IN_PROGRESS"})
    assert move_resp.status_code == 200
    assert move_resp.json()["status"] == "IN_PROGRESS"

    # 9. Connect GitHub (mocked external GitHub API)
    mock_gh_snapshot = {
        "repo_owner": "fastapi",
        "repo_name": "fastapi",
        "repo_url": "https://github.com/fastapi/fastapi",
        "default_branch": "master",
        "is_private": False,
        "stars_count": 80000,
        "forks_count": 6800,
        "open_issues_count": 20,
        "repo_metadata": {"sync_status": "live_github_api"},
        "activities": [
            {"activity_type": "COMMIT", "external_id": "abc123", "title": "Initial commit", "author_login": "dev", "url": "https://github.com/fastapi/fastapi", "occurred_at": None, "raw_metadata": {}},
        ],
    }
    with patch("app.api.v1.security_github_risks.fetch_github_repository_snapshot", return_value=mock_gh_snapshot):
        gh_resp = client.post(
            "/api/v1/github/connect",
            headers=student_hdrs,
            json={"project_id": p1_id, "repo_url": "https://github.com/fastapi/fastapi"},
        )
    assert gh_resp.status_code == 200
    assert gh_resp.json()["repo_name"] == "fastapi"

    # 10. Cybersecurity Assessment
    sec_resp = client.post(
        "/api/v1/security/scan",
        headers=student_hdrs,
        json={"project_id": p1_id, "run_local_bandit": False},
    )
    assert sec_resp.status_code == 200
    sec_data = sec_resp.json()
    assert len(sec_data["findings"]) >= 5
    finding_id = sec_data["findings"][0]["id"]

    rem_resp = client.patch(
        f"/api/v1/security/findings/{finding_id}",
        headers=student_hdrs,
        json={"remediation_status": "REMEDIATED"},
    )
    assert rem_resp.status_code == 200
    assert rem_resp.json()["remediation_status"] == "REMEDIATED"

    # 11. Milestones, Faculty Invite, Approval & Feedback
    ms_resp = client.post(
        "/api/v1/milestones",
        headers=student_hdrs,
        json={"project_id": p1_id, "title": "M1 Architecture", "due_date": overdue_date, "order_index": 1},
    )
    assert ms_resp.status_code == 201
    ms_id = ms_resp.json()["id"]

    inv_mentor = client.post(
        "/api/v1/mentors/invite",
        headers=student_hdrs,
        json={"project_id": p1_id, "mentor_email": "flow.faculty@capstonex.ai", "mentor_role": "FACULTY"},
    )
    assert inv_mentor.status_code == 200

    # Student cannot approve own milestone
    assert client.post(
        f"/api/v1/milestones/{ms_id}/approve",
        headers=student_hdrs,
        json={"decision": "APPROVED"},
    ).status_code == 403

    # Faculty approves milestone & posts feedback
    fb_resp = client.post(
        "/api/v1/feedback",
        headers=faculty_hdrs,
        json={"project_id": p1_id, "milestone_id": ms_id, "category": "ARCHITECTURE", "rating": 5, "content": "Clean separation of concerns."},
    )
    assert fb_resp.status_code == 201

    app_resp = client.post(
        f"/api/v1/milestones/{ms_id}/approve",
        headers=faculty_hdrs,
        json={"decision": "APPROVED", "notes": "Approved M1"},
    )
    assert app_resp.status_code == 200
    assert app_resp.json()["status"] == "APPROVED"

    # 12. Risk Analysis & Adaptive Roadmap (never overwrites ORIGINAL)
    risk_resp = client.post(f"/api/v1/risks/analyze?project_id={p1_id}", headers=student_hdrs)
    assert risk_resp.status_code == 200
    assert risk_resp.json()["analysis_method"] == "transparent_rule_based_heuristics"

    adapt_resp = client.post(f"/api/v1/projects/{p1_id}/roadmap/adapt", headers=student_hdrs)
    assert adapt_resp.status_code == 200
    rec_id = adapt_resp.json()["id"]
    assert adapt_resp.json()["roadmap_type"] == "RECOMMENDED"
    assert adapt_resp.json()["is_approved"] is False

    approve_rm = client.post(f"/api/v1/projects/{p1_id}/roadmap/{rec_id}/approve", headers=student_hdrs)
    assert approve_rm.status_code == 200
    assert approve_rm.json()["is_active"] is True

    all_rms = client.get(f"/api/v1/projects/{p1_id}/roadmaps", headers=student_hdrs).json()
    orig = next(r for r in all_rms if r["id"] == orig_rm_id)
    assert orig["roadmap_type"] == "ORIGINAL"  # Baseline preserved

    # 13. Complete Project & Verify Analytics
    comp_proj = client.post(f"/api/v1/projects/{p1_id}/complete", headers=student_hdrs)
    assert comp_proj.status_code == 200
    assert comp_proj.json()["status"] == "COMPLETED"

    dash = client.get(f"/api/v1/analytics/dashboard?project_id={p1_id}", headers=student_hdrs)
    assert dash.status_code == 200
    assert dash.json()["data_provenance"] == "live_database_aggregates"

    # 14. Real Mentor Lab: Student sends problem request -> Mentor views & replies -> Student resolves
    faculty_me = client.get("/api/v1/auth/me", headers=faculty_hdrs).json()
    req_resp = client.post(
        "/api/v1/mentors/requests",
        headers=student_hdrs,
        json={
            "project_id": p1_id,
            "mentor_id": faculty_me["id"],
            "subject": "Need help optimizing PostgreSQL index on evidence_items",
            "category": "DATABASE",
            "priority": "HIGH",
            "description": "Our similarity query is scanning all rows; should we add a composite index?",
        },
    )
    assert req_resp.status_code == 201
    req_id = req_resp.json()["id"]
    assert req_resp.json()["status"] == "OPEN"

    # Mentor sees request in their portal queue
    mentor_queue = client.get("/api/v1/mentors/requests", headers=faculty_hdrs)
    assert mentor_queue.status_code == 200
    assert any(r["id"] == req_id for r in mentor_queue.json())

    # Mentor replies via their portal
    reply_resp = client.post(
        f"/api/v1/mentors/requests/{req_id}/replies",
        headers=faculty_hdrs,
        json={"content": "Add a composite index on (project_id, similarity_score) and limit top-K."},
    )
    assert reply_resp.status_code == 200
    assert reply_resp.json()["status"] == "REPLIED"
    assert len(reply_resp.json()["replies"]) == 1

    # Student sees reply & marks resolved
    student_reqs = client.get("/api/v1/mentors/requests", headers=student_hdrs).json()
    matched = next(r for r in student_reqs if r["id"] == req_id)
    assert matched["replies"][0]["author_role"] == "FACULTY"

    res_resp = client.patch(
        f"/api/v1/mentors/requests/{req_id}/status",
        headers=student_hdrs,
        json={"status": "RESOLVED"},
    )
    assert res_resp.status_code == 200
    assert res_resp.json()["status"] == "RESOLVED"
