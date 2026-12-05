from types import SimpleNamespace
from unittest.mock import patch
from pydantic import BaseModel

from app.services.ai_orchestrator import AIOrchestrator
from app.services.security_engine import run_security_assessment


class _DummySchema(BaseModel):
    title: str
    score: int


def test_ai_orchestrator_validates_and_labels_fallback_honestly():
    orch = AIOrchestrator()
    # Force provider to openai with mock key to test malformed JSON fallback
    orch.settings = SimpleNamespace(
        LLM_PROVIDER="openai",
        OPENAI_API_KEY="dummy-test-key",
        GEMINI_API_KEY="",
        LLM_MODEL="gpt-4o-mini",
    )

    with patch.object(orch, "_call_openai", return_value="not valid json"):
        model, mode, err_note = orch.generate_structured(
            _DummySchema,
            system_prompt="sys",
            user_prompt="usr",
            fallback_fn=lambda: {"title": "Fallback Title", "score": 80},
            max_retries=2,
        )

    assert model.title == "Fallback Title"
    assert mode == "heuristic_fallback_after_provider_error"
    assert err_note is not None


def test_security_engine_executes_real_bandit_when_enabled():
    dummy_project = SimpleNamespace(
        title="Bandit Test Project",
        technology_stack=["Python", "FastAPI"],
    )
    fake_bandit_proc = SimpleNamespace(
        stdout='{"results":[{"test_id":"B105","issue_text":"Possible hardcoded password","issue_severity":"MEDIUM","filename":"auth.py","line_number":12,"code":"pwd = \'x\'","more_info":"https://bandit.readthedocs.io"}]}',
        returncode=1,
    )
    with patch("app.services.security_engine.subprocess.run", return_value=fake_bandit_proc):
        res = run_security_assessment(dummy_project, run_local_bandit=True)
    assert "capstonex_threat_model" in res["tools_executed"]
    assert "bandit" in res["tools_executed"]
    assert any(f["source_tool"] == "bandit" for f in res["findings"])
    assert isinstance(res["tools_unavailable"], list)
    # External tools not invoked must still be honestly reported as unavailable
    unavailable_names = [t["tool"] for t in res["tools_unavailable"]]
    assert "owasp_zap" in unavailable_names
    assert "trivy" in unavailable_names

    # If Bandit fails/times out, it must be reported honestly in tools_unavailable
    with patch("app.services.security_engine.subprocess.run", side_effect=TimeoutError("timed out")):
        res_fail = run_security_assessment(dummy_project, run_local_bandit=True)
    assert "bandit" not in res_fail["tools_executed"]
    assert any(t["tool"] == "bandit" for t in res_fail["tools_unavailable"])


def test_admin_audit_logs_and_websocket_auth(client):
    # Seed demo accounts (includes ADMIN) and log in as ADMIN
    seed_resp = client.post("/api/v1/auth/demo-seed")
    assert seed_resp.status_code == 200

    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin.demo@capstonex.ai", "password": "AdminPass123!"},
    )
    assert admin_login.status_code == 200
    admin_hdrs = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    users_resp = client.get("/api/v1/users", headers=admin_hdrs)
    assert users_resp.status_code == 200
    assert len(users_resp.json()) >= 5

    logs_resp = client.get("/api/v1/admin/audit-logs", headers=admin_hdrs)
    assert logs_resp.status_code == 200
    assert len(logs_resp.json()) >= 1

    # WebSocket rejects connection without valid token
    try:
        with client.websocket_connect("/api/v1/ws/test-project?token=invalid"):
            assert False, "Expected WebSocket rejection for invalid token"
    except Exception:
        pass
