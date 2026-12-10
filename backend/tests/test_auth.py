import uuid

from fastapi.testclient import TestClient

from app.main import app


def test_register_requires_ley1581_consent() -> None:
    with TestClient(app) as client:
        resp = client.post(
            "/api/v1/auth/register",
            json={
                "email": f"noconsent-{uuid.uuid4().hex[:8]}@example.com",
                "password": "ClaveSeguraColombia2026!",
                "consent_accepted": False,
            },
        )
        assert resp.status_code == 400


def test_full_auth_lifecycle_and_rbac() -> None:
    with TestClient(app) as client:
        email = f"ciudadano-{uuid.uuid4().hex[:8]}@example.com"
        password = "ClaveSeguraColombia2026!"

        # 1. Registro
        reg = client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": password, "consent_accepted": True},
        )
        assert reg.status_code == 201
        verify_token = reg.json()["dev_verification_token"]

        # 2. Verificación de correo
        ver = client.post("/api/v1/auth/verify-email", json={"token": verify_token})
        assert ver.status_code == 200

        # 3. Login
        login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
        assert login.status_code == 200
        tokens = login.json()
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        # 4. Perfil autenticado
        me = client.get("/api/v1/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["email"] == email
        assert me.json()["email_verified_at"] is not None

        # 5. RBAC: usuario estándar no puede entrar a ruta ADMIN
        admin_check = client.get("/api/v1/auth/admin-check", headers=headers)
        assert admin_check.status_code == 403

        # 6. Revocación total invalida el access token activo en servidor
        rev = client.post("/api/v1/auth/revoke-all", headers=headers)
        assert rev.status_code == 200

        me_after = client.get("/api/v1/auth/me", headers=headers)
        assert me_after.status_code == 401
