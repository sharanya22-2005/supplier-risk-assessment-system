from fastapi.testclient import TestClient
from backend.main import app
from database.seed import seed_database


def test_full_end_to_end_supplier_lifecycle():
    seed_database(210)
    client = TestClient(app)

    # 1. Login as Procurement Manager
    login_res = client.post(
        "/api/auth/login",
        json={"email": "rajesh.mgr@automfg.com", "password": "Manager@123"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Check Dashboard Stats (210 seeded suppliers)
    stats_res = client.get("/api/suppliers/stats", headers=headers)
    assert stats_res.status_code == 200
    assert stats_res.json()["total_suppliers"] >= 210

    # 3. Register a new Supplier missing mandatory IATF certification
    reg_res = client.post(
        "/api/suppliers",
        headers=headers,
        json={
            "name": "Test Auto Components Ltd.",
            "contact_person": "Karthik Rao",
            "contact_email": "karthik@testauto.in",
            "contact_phone": "+91-9900112233",
            "registration_number": "REG-TEST-778899",
            "category": "Spare Parts",
            "location": "Bengaluru, Karnataka",
        },
    )
    assert reg_res.status_code == 200
    sup_code = reg_res.json()["supplier_code"]

    # 4. Verify Documents (GST & License true, Mandatory Certification false)
    doc_res = client.put(
        f"/api/suppliers/{sup_code}/documents",
        headers=headers,
        json={
            "gst_registered": True,
            "gst_number": "29AABCT7788R1Z1",
            "business_license": True,
            "mandatory_certifications": False,
            "certification_details": "Pending audit",
        },
    )
    assert doc_res.status_code == 200

    # 5. Submit Assessment -> Expect High Risk Flag due to missing certification
    assess_res = client.post(
        f"/api/suppliers/{sup_code}/assessment",
        headers=headers,
        json={
            "delivery_capability_score": 9,
            "on_time_delivery_rate": 96.0,
            "quality_complaints_count": 0,
            "quality_rating": 9,
            "financial_stability_rating": "Strong",
            "meets_minimum_compliance": True,
        },
    )
    assert assess_res.status_code == 200
    assert assess_res.json()["risk_report"]["risk_level"] == "High Risk"

    # 6. Manager requests additional documents
    dec_res = client.patch(
        f"/api/suppliers/{sup_code}/decision",
        headers=headers,
        json={
            "decision": "Docs Requested",
            "remarks": "Please upload valid IATF 16949 certificate before final approval.",
        },
    )
    assert dec_res.status_code == 200
    assert dec_res.json()["approval_status"] == "Docs Requested"
