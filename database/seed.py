import random
import bcrypt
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

PREFIXES = [
    "Apex", "Bharat", "Kaveri", "Deccan", "Vanguard", "Shakti", "Precision",
    "AutoTech", "Mahindra-Ancillary", "Indus", "Triveni", "Omega", "Delta",
    "Sterling", "Prime", "Narmada", "Titan", "Zenith", "Astra", "Magna", "Continental-India"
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


def _hash_pw(raw: str) -> str:
    return bcrypt.hashpw(raw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _evaluate_seed_risk(docs: dict, assess: dict):
    score = 0
    reasons = []

    if not docs["gst_registered"]:
        score += 45
        reasons.append("Missing valid GST registration.")
    if not docs["business_license"]:
        score += 45
        reasons.append("Missing valid business license.")
    if not docs["mandatory_certifications"]:
        score += 50
        reasons.append("Missing mandatory industry certifications (IATF 16949 / ISO 9001).")
    if not assess["meets_minimum_compliance"]:
        score += 40
        reasons.append("Does not meet company minimum compliance standards.")

    if assess["quality_complaints_count"] >= 3:
        score += 30
        reasons.append(f"Repeated quality complaints recorded ({assess['quality_complaints_count']} incidents).")
    elif assess["quality_complaints_count"] > 0:
        score += 10
        reasons.append(f"Minor quality complaint history ({assess['quality_complaints_count']} incident(s)).")

    if assess["on_time_delivery_rate"] < 85.0 or assess["delivery_capability_score"] < 6:
        score += 25
        reasons.append(
            f"Poor delivery performance ({assess['on_time_delivery_rate']}% on-time rate, capability {assess['delivery_capability_score']}/10)."
        )

    if assess["financial_stability"] == FinancialStability.WEAK:
        score += 25
        reasons.append("Weak financial stability rating increases supply chain disruption risk.")
    elif assess["financial_stability"] == FinancialStability.MODERATE:
        score += 10
        reasons.append("Moderate financial stability; periodic monitoring advised.")

    if not reasons:
        reasons.append("Complete documentation, strong delivery metrics, and zero quality complaints.")

    score = min(score, 100)
    if score >= 50:
        level = RiskLevel.HIGH
    elif score >= 25:
        level = RiskLevel.MEDIUM
    else:
        level = RiskLevel.LOW

    return score, level, reasons


def seed_database(total_suppliers: int = 210):
    init_db()
    db = SessionLocal()

    try:
        if db.query(Supplier).count() > 0:
            print("Database already contains seeded suppliers. Skipping.")
            return

        # 1. Seed default Admin & Procurement Managers
        users = [
            User(
                user_code="ADM-001",
                full_name="Ananya Sharma",
                email="admin@automfg.com",
                password_hash=_hash_pw("Admin@123"),
                role=UserRole.ADMIN,
            ),
            User(
                user_code="MGR-101",
                full_name="Rajesh Kulkarni",
                email="rajesh.mgr@automfg.com",
                password_hash=_hash_pw("Manager@123"),
                role=UserRole.PROCUREMENT_MANAGER,
            ),
            User(
                user_code="MGR-102",
                full_name="Priya Nair",
                email="priya.mgr@automfg.com",
                password_hash=_hash_pw("Manager@123"),
                role=UserRole.PROCUREMENT_MANAGER,
            ),
        ]
        db.add_all(users)

        # 2. Seed 210 Automobile Suppliers across all risk archetypes
        rng = random.Random(42)
        categories = list(BusinessCategory)

        for idx in range(1, total_suppliers + 1):
            sup_code = f"SUP-{idx:03d}"
            category = categories[idx % len(categories)]
            prefix = PREFIXES[idx % len(PREFIXES)]
            suffix = SUFFIXES[category][(idx // len(PREFIXES)) % len(SUFFIXES[category])]
            name = f"{prefix} {suffix} #{idx}"
            city = CITIES[idx % len(CITIES)]

            # Deterministic profile distribution: ~55% Low Risk, ~25% Medium Risk, ~20% High Risk
            bucket = idx % 20
            if bucket in (0, 5, 10, 15):  # High Risk (20%)
                gst_ok = bucket != 0
                lic_ok = True
                cert_ok = bucket not in (5, 15)
                min_comp = bucket != 10
                delivery_cap = rng.randint(3, 6)
                otd_rate = round(rng.uniform(68.0, 84.5), 1)
                complaints = rng.randint(3, 7)
                qual_rating = rng.randint(3, 6)
                fin_stab = FinancialStability.WEAK if bucket in (0, 10) else FinancialStability.MODERATE
                status = ApprovalStatus.REJECTED if bucket == 0 else (
                    ApprovalStatus.DOCS_REQUESTED if bucket == 5 else ApprovalStatus.PENDING_REVIEW
                )
            elif bucket in (2, 6, 9, 13, 17):  # Medium Risk (25%)
                gst_ok = True
                lic_ok = True
                cert_ok = True
                min_comp = True
                delivery_cap = rng.randint(5, 7)
                otd_rate = round(rng.uniform(81.0, 89.5), 1)
                complaints = rng.randint(1, 2)
                qual_rating = rng.randint(6, 8)
                fin_stab = FinancialStability.MODERATE
                status = ApprovalStatus.PENDING_REVIEW if bucket in (2, 9) else ApprovalStatus.APPROVED
            else:  # Low Risk (55%)
                gst_ok = True
                lic_ok = True
                cert_ok = True
                min_comp = True
                delivery_cap = rng.randint(8, 10)
                otd_rate = round(rng.uniform(92.0, 99.5), 1)
                complaints = 0
                qual_rating = rng.randint(8, 10)
                fin_stab = FinancialStability.STRONG
                status = ApprovalStatus.APPROVED if idx % 3 != 0 else ApprovalStatus.PENDING_REVIEW

            supplier = Supplier(
                supplier_code=sup_code,
                name=name,
                contact_person=f"Vendor Contact {idx}",
                contact_email=f"sales{idx}@vendorauto.in",
                contact_phone=f"+91-98{idx:08d}"[:14],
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
                certification_details="IATF 16949:2016, ISO 9001:2015" if cert_ok else "Missing IATF 16949",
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
                assessor_notes="Automated baseline onboarding audit.",
            )
            db.add(assess_row)

            score, level, reasons = _evaluate_seed_risk(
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
                    "financial_stability": fin_stab,
                },
            )

            report_row = RiskReport(
                supplier_id=supplier.id,
                risk_score=score,
                risk_level=level,
                reasons=reasons,
            )
            db.add(report_row)

            if status in (ApprovalStatus.APPROVED, ApprovalStatus.REJECTED, ApprovalStatus.DOCS_REQUESTED):
                db.add(
                    ApprovalLog(
                        supplier_id=supplier.id,
                        manager_id="MGR-101",
                        previous_status=ApprovalStatus.PENDING_REVIEW.value,
                        new_status=status.value,
                        remarks=f"Initial procurement decision: {status.value} ({level.value}).",
                    )
                )

        db.commit()
        print(f"Successfully seeded {len(users)} users and {total_suppliers} automobile suppliers.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
