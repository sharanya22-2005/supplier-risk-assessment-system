import random
import hashlib
from datetime import datetime, timezone
from database.connection import SessionLocal, init_db
from database.models import (
    User,
    UserRole,
    Supplier,
    BusinessCategory,
    ApprovalStatus,
    SupplierDocument,
    SupplierAssessment,
    FinancialStability,
    RiskReport,
    RiskLevel,
    ApprovalLog,
)
from risk_engine.scorer import evaluate_supplier_risk

PREFIXES = [
    "Apex", "Bharat", "Kaveri", "Deccan", "Vanguard", "Shakti", "Precision",
    "AutoTech", "Sundaram", "Indus", "Triveni", "Omega", "Delta",
    "Sterling", "Prime", "Narmada", "Titan", "Zenith", "Astra", "Magna", "Sona"
]

SUFFIXES = {
    BusinessCategory.RAW_MATERIALS: ["Steels & Alloys", "Castings Ltd.", "Forgings Pvt. Ltd.", "Polymers & Rubber", "Metals Corp."],
    BusinessCategory.SPARE_PARTS: ["Gears & Transmissions", "Brake Systems", "Axle & Chassis Works", "Fasteners Ltd.", "Suspension Components"],
    BusinessCategory.ELECTRONIC_COMPONENTS: ["Automotive Electronics", "Sensor Systems", "EV Powertrains", "Harness & Wiring", "Embedded Controls"],
}

CITIES = [
    "Pune, Maharashtra",
    "Chennai, Tamil Nadu",
    "Bengaluru, Karnataka",
    "Gurugram, Haryana",
    "Sanand, Gujarat",
    "Jamshedpur, Jharkhand",
    "Hosur, Tamil Nadu",
    "Chakan, Maharashtra",
    "Pantnagar, Uttarakhand",
    "Sriperumbudur, Tamil Nadu",
]


def hash_password(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def seed_database(total_suppliers: int = 210):
    init_db()
    db = SessionLocal()

    try:
        if db.query(Supplier).count() > 0:
            return

        users = [
            User(
                user_code="ADM-001",
                full_name="Ananya Sharma",
                email="admin@automfg.com",
                password_hash=hash_password("Admin@123"),
                role=UserRole.ADMIN,
            ),
            User(
                user_code="MGR-101",
                full_name="Rajesh Kulkarni",
                email="rajesh.mgr@automfg.com",
                password_hash=hash_password("Manager@123"),
                role=UserRole.PROCUREMENT_MANAGER,
            ),
            User(
                user_code="MGR-102",
                full_name="Priya Nair",
                email="priya.mgr@automfg.com",
                password_hash=hash_password("Manager@123"),
                role=UserRole.PROCUREMENT_MANAGER,
            ),
        ]
        db.add_all(users)

        rng = random.Random(42)
        categories = list(BusinessCategory)

        for idx in range(1, total_suppliers + 1):
            sup_code = f"SUP-{idx:03d}"
            category = categories[idx % len(categories)]
            prefix = PREFIXES[idx % len(PREFIXES)]
            suffix = SUFFIXES[category][(idx // len(PREFIXES)) % len(SUFFIXES[category])]
            name = f"{prefix} {suffix}"
            city = CITIES[idx % len(CITIES)]

            bucket = idx % 20
            if bucket in (0, 5, 10, 15):  # ~20% High Risk
                gst_ok = bucket != 0
                lic_ok = True
                cert_ok = bucket not in (5, 15)
                min_comp = bucket != 10
                delivery_cap = rng.randint(4, 6)
                otd_rate = round(rng.uniform(70.0, 84.5), 1)
                complaints = rng.randint(3, 6)
                qual_rating = rng.randint(4, 6)
                fin_stab = FinancialStability.WEAK if bucket in (0, 10) else FinancialStability.MODERATE
                status = ApprovalStatus.REJECTED if bucket == 0 else (
                    ApprovalStatus.DOCS_REQUESTED if bucket == 5 else ApprovalStatus.PENDING_REVIEW
                )
            elif bucket in (2, 6, 9, 13, 17):  # ~25% Medium Risk
                gst_ok = True
                lic_ok = True
                cert_ok = True
                min_comp = True
                delivery_cap = rng.randint(5, 7)
                otd_rate = round(rng.uniform(81.5, 89.0), 1)
                complaints = rng.randint(1, 2)
                qual_rating = rng.randint(6, 8)
                fin_stab = FinancialStability.MODERATE
                status = ApprovalStatus.PENDING_REVIEW if bucket in (2, 9) else ApprovalStatus.APPROVED
            else:  # ~55% Low Risk
                gst_ok = True
                lic_ok = True
                cert_ok = True
                min_comp = True
                delivery_cap = rng.randint(8, 10)
                otd_rate = round(rng.uniform(92.5, 99.5), 1)
                complaints = 0
                qual_rating = rng.randint(8, 10)
                fin_stab = FinancialStability.STRONG
                status = ApprovalStatus.APPROVED if idx % 3 != 0 else ApprovalStatus.PENDING_REVIEW

            supplier = Supplier(
                supplier_code=sup_code,
                name=f"{name} ({sup_code})",
                contact_person=f"Arjun Mehta #{idx}",
                contact_email=f"procurement.{sup_code.lower()}@vendorauto.in",
                contact_phone=f"+91-9845{idx:06d}"[:14],
                registration_number=f"REG-AUTO-{1000 + idx}",
                category=category,
                location=city,
                approval_status=status,
            )
            db.add(supplier)
            db.flush()

            doc_row = SupplierDocument(
                supplier_id=supplier.id,
                gst_registered=gst_ok,
                gst_number=f"29AABCU{1000 + idx}R1Z5" if gst_ok else None,
                business_license=lic_ok,
                mandatory_certifications=cert_ok,
                certification_details="IATF 16949:2016, ISO 9001:2015" if cert_ok else "Pending IATF 16949 Certificate",
                verified_by="MGR-101" if gst_ok and lic_ok and cert_ok else None,
                verified_at=datetime.now(timezone.utc) if gst_ok and lic_ok and cert_ok else None,
            )
            db.add(doc_row)

            assess_row = SupplierAssessment(
                supplier_id=supplier.id,
                delivery_capability_score=delivery_cap,
                on_time_delivery_rate=otd_rate,
                quality_complaints_count=complaints,
                quality_rating=qual_rating,
                financial_stability_rating=fin_stab,
                meets_minimum_compliance=min_comp,
                assessor_notes="Initial onboarding audit record.",
            )
            db.add(assess_row)

            risk_out = evaluate_supplier_risk(
                {
                    "gst_registered": gst_ok,
                    "business_license": lic_ok,
                    "mandatory_certifications": cert_ok,
                },
                {
                    "meets_minimum_compliance": min_comp,
                    "quality_complaints_count": complaints,
                    "on_time_delivery_rate": otd_rate,
                    "delivery_capability_score": delivery_cap,
                    "financial_stability_rating": fin_stab.value,
                },
            )

            report_row = RiskReport(
                supplier_id=supplier.id,
                risk_score=risk_out.risk_score,
                risk_level=RiskLevel(risk_out.risk_level),
                reasons=risk_out.reasons,
            )
            db.add(report_row)

            if status in (ApprovalStatus.APPROVED, ApprovalStatus.REJECTED, ApprovalStatus.DOCS_REQUESTED):
                db.add(
                    ApprovalLog(
                        supplier_id=supplier.id,
                        manager_id="MGR-101",
                        previous_status=ApprovalStatus.PENDING_REVIEW.value,
                        new_status=status.value,
                        remarks=f"Procurement review completed: marked {status.value} ({risk_out.risk_level}).",
                    )
                )

        db.commit()
    finally:
        db.close()
