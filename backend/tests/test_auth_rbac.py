from app.core.security import hash_password, verify_password
from app.models.user import User


def register_and_get_headers(client, email: str, full_name: str, password: str, role: str = "STUDENT") -> tuple[dict, dict]:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": full_name, "password": password, "role": role},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data


def test_argon2_hashing_and_auth_lifecycle(client):
    hashed = hash_password("SecurePass123")
    assert hashed.startswith("$argon2")
    assert verify_password("SecurePass123", hashed)
    assert not verify_password("WrongPass123", hashed)

    headers, reg_data = register_and_get_headers(
        client, "auth.student@capstonex.ai", "Auth Student", "StrongPass123", "STUDENT"
    )
    assert reg_data["user"]["role"] == "STUDENT"

    # Duplicate email rejected
    dup = client.post(
        "/api/v1/auth/register",
        json={"email": "auth.student@capstonex.ai", "full_name": "Dup", "password": "StrongPass123", "role": "STUDENT"},
    )
    assert dup.status_code == 409

    # Login
    login_resp = client.post("/api/v1/auth/login", json={"email": "auth.student@capstonex.ai", "password": "StrongPass123"})
    assert login_resp.status_code == 200
    tokens = login_resp.json()

    # Refresh token rotation
    ref_resp = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert ref_resp.status_code == 200
    rotated = ref_resp.json()
    assert rotated["refresh_token"] != tokens["refresh_token"]

    # Reusing old refresh token fails
    reuse_resp = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert reuse_resp.status_code == 401

    # Password reset flow
    reset_req = client.post("/api/v1/auth/password-reset/request", json={"email": "auth.student@capstonex.ai"})
    assert reset_req.status_code == 200
    dev_tok = reset_req.json().get("dev_reset_token")
    assert dev_tok
    confirm_resp = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": dev_tok, "new_password": "NewStrongPass99"},
    )
    assert confirm_resp.status_code == 200

    # Logout revokes tokens
    logout_resp = client.post("/api/v1/auth/logout", headers=headers, json={})
    assert logout_resp.status_code == 200


def test_rbac_enforcement_and_isolation(client):
    student_headers, _ = register_and_get_headers(
        client, "rbac.student@capstonex.ai", "RBAC Student", "StrongPass123", "STUDENT"
    )
    other_headers, _ = register_and_get_headers(
        client, "rbac.other@capstonex.ai", "Other Student", "StrongPass123", "STUDENT"
    )

    # Unauthenticated blocked
    assert client.get("/api/v1/projects").status_code == 401

    # Student cannot self-register as ADMIN
    admin_reg = client.post(
        "/api/v1/auth/register",
        json={"email": "bad.admin@capstonex.ai", "full_name": "Bad", "password": "StrongPass123", "role": "ADMIN"},
    )
    assert admin_reg.status_code == 422

    # Student cannot access Admin endpoints
    assert client.get("/api/v1/users", headers=student_headers).status_code == 403
    assert client.get("/api/v1/admin/audit-logs", headers=student_headers).status_code == 403

    # Create project as student 1
    proj_resp = client.post(
        "/api/v1/projects",
        headers=student_headers,
        json={
            "title": "Isolated Capstone System",
            "problem_statement": "Testing strict cross-tenant project access controls.",
            "proposed_solution": "Enforce server-side ownership guards.",
            "target_users": "Engineers",
            "domain": "Security",
        },
    )
    assert proj_resp.status_code == 201
    proj_id = proj_resp.json()["id"]

    # Student 2 cannot read or modify Student 1's project
    assert client.get(f"/api/v1/projects/{proj_id}", headers=other_headers).status_code == 403
    assert client.post(f"/api/v1/projects/{proj_id}/select", headers=other_headers).status_code == 403
