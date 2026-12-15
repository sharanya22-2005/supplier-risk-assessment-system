import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.workflow.routes import router as workflow_router
from backend.workflow.service import SUPPLIER_WORKFLOW_DB
from backend.auth.routes import router as auth_router
from backend.auth.security import initialize_auth_database, get_db_connection, hash_password

app = FastAPI()
app.include_router(auth_router)
app.include_router(workflow_router)
client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_workflow_db():
    SUPPLIER_WORKFLOW_DB.clear()


@pytest.fixture(autouse=True)
def authenticate_manager():
    initialize_auth_database()
    connection = get_db_connection()
    try:
        connection.execute("DELETE FROM users")
        connection.execute(
            """
            INSERT INTO users (user_code, full_name, email, password_hash, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, 1, datetime('now'))
            """,
            ("MGR-TEST", "Test Manager", "manager@test.local", hash_password("Manager@123!"), "Procurement Manager"),
        )
        connection.commit()
    finally:
        connection.close()
    login = client.post("/api/auth/login", json={"email": "manager@test.local", "password": "Manager@123!"})
    assert login.status_code == 200
    yield
    SUPPLIER_WORKFLOW_DB.clear()


def test_low_risk_supplier_assessment_and_approval_flow():
    supplier_id = "SUP-E2E-001"

    # Step 1: Submit strong supplier assessment
    assessment_payload = {
        "delivery_capability_score": 9,
        "on_time_delivery_rate": 96.5,
        "quality_complaints_count": 0,
        "quality_rating": 9,
        "financial_stability_rating": "Strong",
        "meets_minimum_compliance": True,
        "assessor_notes": "All ISO and GST records verified.",
    }
    res = client.post(f"/api/suppliers/{supplier_id}/assessment", json=assessment_payload)
    assert res.status_code == 200
    body = res.json()
    assert body["risk_evaluation"]["risk_level"] == "Low Risk"
    assert body["risk_evaluation"]["risk_score"] < 25
    assert body["updated_status"] == "Pending Review"

    # Step 2: Procurement Manager approves supplier
    decision_payload = {
        "decision": "Approved",
        "manager_id": "MGR-202",
        "remarks": "Low risk profile verified; approved for onboarding.",
    }
    decision_res = client.patch(f"/api/suppliers/{supplier_id}/decision", json=decision_payload)
    assert decision_res.status_code == 200
    decision_body = decision_res.json()
    assert decision_body["previous_status"] == "Pending Review"
    assert decision_body["current_status"] == "Approved"

    # Step 3: Verify audit trail
    workflow_res = client.get(f"/api/suppliers/{supplier_id}/workflow")
    assert workflow_res.status_code == 200
    assert len(workflow_res.json()["audit_log"]) == 2


def test_high_risk_supplier_triggers_reasons_and_rejection():
    supplier_id = "SUP-E2E-002"

    # Step 1: Submit supplier with repeated complaints & poor delivery
    assessment_payload = {
        "delivery_capability_score": 4,
        "on_time_delivery_rate": 72.0,
        "quality_complaints_count": 5,
        "quality_rating": 4,
        "financial_stability_rating": "Weak",
        "meets_minimum_compliance": False,
    }
    res = client.post(f"/api/suppliers/{supplier_id}/assessment", json=assessment_payload)
    assert res.status_code == 200
    body = res.json()
    assert body["risk_evaluation"]["risk_level"] == "High Risk"
    assert body["risk_evaluation"]["risk_score"] >= 50
    assert len(body["risk_evaluation"]["reasons"]) >= 3

    # Step 2: Manager rejects high-risk supplier
    decision_res = client.patch(
        f"/api/suppliers/{supplier_id}/decision",
        json={
            "decision": "Rejected",
            "manager_id": "MGR-202",
            "remarks": "Failed minimum compliance and high defect history.",
        },
    )
    assert decision_res.status_code == 200
    assert decision_res.json()["current_status"] == "Rejected"


def test_decision_before_assessment_returns_404():
    res = client.patch(
        "/api/suppliers/SUP-UNASSESSED/decision",
        json={
            "decision": "Approved",
            "manager_id": "MGR-202",
            "remarks": "Attempting premature approval.",
        },
    )
    assert res.status_code == 404
