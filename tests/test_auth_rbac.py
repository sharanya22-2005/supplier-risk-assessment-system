import os
import tempfile

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.gettempdir()}/supplier_auth_tests.db"
os.environ["JWT_SECRET"] = "test-only-secret-with-enough-entropy"

from backend.app import app
from backend.auth.security import get_db_connection, initialize_auth_database, hash_password

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_users():
    initialize_auth_database()
    connection = get_db_connection()
    try:
        connection.execute("DELETE FROM users")
        connection.executemany(
            """
            INSERT INTO users (user_code, full_name, email, password_hash, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
            """,
            [
                ("ADM-001", "Test Administrator", "admin@test.local", hash_password("Admin@123!"), "Admin", 1),
                ("MGR-001", "Test Manager", "manager@test.local", hash_password("Manager@123!"), "Procurement Manager", 1),
                ("MGR-INACTIVE", "Inactive Manager", "inactive@test.local", hash_password("Manager@123!"), "Procurement Manager", 0),
            ],
        )
        connection.commit()
    finally:
        connection.close()
    yield


def login(email: str, password: str):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_administrator_login_and_me():
    response = login("admin@test.local", "Admin@123!")
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "Administrator"
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["role"] == "Administrator"


def test_procurement_manager_login():
    response = login("manager@test.local", "Manager@123!")
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "Procurement Manager"


@pytest.mark.parametrize(
    ("email", "password"),
    [
        ("manager@test.local", "wrong-password"),
        ("unknown@test.local", "Manager@123!"),
        ("inactive@test.local", "Manager@123!"),
    ],
)
def test_failed_and_inactive_logins(email, password):
    response = login(email, password)
    assert response.status_code == 401
    assert "credentials" in response.text.lower()


def test_me_requires_authentication():
    client.cookies.clear()
    assert client.get("/api/auth/me").status_code == 401


def test_role_authorization_and_privilege_escalation():
    client.cookies.clear()
    login("admin@test.local", "Admin@123!")
    created = client.post(
        "/api/auth/users",
        json={
            "full_name": "Authorized Manager",
            "email": "authorized@test.local",
            "password": "Secure@Password123",
            "role": "Procurement Manager",
        },
    )
    assert created.status_code == 201

    client.cookies.clear()
    login("manager@test.local", "Manager@123!")
    denied = client.post(
        "/api/auth/users",
        json={
            "full_name": "Escalated Admin",
            "email": "escalated@test.local",
            "password": "Secure@Password123",
            "role": "Administrator",
        },
    )
    assert denied.status_code == 403
    assert client.get("/api/auth/me").status_code == 200


def test_logout_invalidates_session():
    login("manager@test.local", "Manager@123!")
    assert client.get("/api/auth/me").status_code == 200
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/me").status_code == 401
