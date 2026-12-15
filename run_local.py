import os
import json
import sqlite3
import hashlib
import secrets
import random
from datetime import datetime, timezone
from urllib.parse import urlparse, parse_qs
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

DB_PATH = os.path.join("database", "supplier_risk_pure.db")
os.makedirs("database", exist_ok=True)

ACTIVE_SESSIONS = {}
RISK_CONFIG = {
    "high_risk_threshold": 50,
    "medium_risk_threshold": 25,
    "weights": {
        "missing_gst": 45,
        "missing_business_license": 45,
        "missing_mandatory_certifications": 50,
        "failed_minimum_compliance": 40,
        "repeated_quality_complaints": 30,
        "minor_quality_complaints": 10,
        "poor_delivery_performance": 25,
        "weak_financial_stability": 25,
        "moderate_financial_stability": 10,
    },
}


def hash_pw(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def evaluate_risk(docs: dict, assess: dict) -> dict:
    w = RISK_CONFIG["weights"]
    score = 0
    reasons = []
    breakdown = []

    if not docs.get("gst_registered"):
        score += w["missing_gst"]
        reasons.append("Missing valid GST registration certificate.")
        breakdown.append({"factor": "GST Registration", "impact": f"+{w['missing_gst']}", "status": "Critical Gap"})

    if not docs.get("business_license"):
        score += w["missing_business_license"]
        reasons.append("Missing active state/municipal business license.")
        breakdown.append({"factor": "Business License", "impact": f"+{w['missing_business_license']}", "status": "Critical Gap"})

    if not docs.get("mandatory_certifications"):
        score += w["missing_mandatory_certifications"]
        reasons.append("Missing mandatory automotive certifications (IATF 16949 / ISO 9001) — automatic High-Risk flag.")
        breakdown.append({"factor": "Mandatory Certifications", "impact": f"+{w['missing_mandatory_certifications']}", "status": "High-Risk Flag"})

    if not assess.get("meets_minimum_compliance", True):
        score += w["failed_minimum_compliance"]
        reasons.append("Supplier failed minimum company EHS & quality compliance standards.")
        breakdown.append({"factor": "Minimum Compliance", "impact": f"+{w['failed_minimum_compliance']}", "status": "Critical Gap"})

    complaints = int(assess.get("quality_complaints_count", 0))
    qual_rating = int(assess.get("quality_rating", 8))
    if complaints >= 3:
        score += w["repeated_quality_complaints"]
        reasons.append(f"Repeated quality complaints ({complaints} recorded defects/rejections in past cycles).")
        breakdown.append({"factor": "Quality History", "impact": f"+{w['repeated_quality_complaints']}", "status": "Warning"})
    elif complaints > 0:
        score += w["minor_quality_complaints"]
        reasons.append(f"Minor quality complaint history ({complaints} isolated incident(s)).")
        breakdown.append({"factor": "Quality History", "impact": f"+{w['minor_quality_complaints']}", "status": "Watch"})
    elif qual_rating >= 8:
        breakdown.append({"factor": "Quality Track Record", "impact": "0 (Positive)", "status": "Strong"})

    otd = float(assess.get("on_time_delivery_rate", 95.0))
    cap = int(assess.get("delivery_capability_score", 8))
    if otd < 85.0 or cap < 6:
        score += w["poor_delivery_performance"]
        reasons.append(f"Poor delivery schedule performance ({otd:.1f}% on-time delivery; capacity score {cap}/10).")
        breakdown.append({"factor": "Delivery Capability", "impact": f"+{w['poor_delivery_performance']}", "status": "Warning"})
    else:
        breakdown.append({"factor": "Delivery Capability", "impact": "0 (Positive)", "status": "Strong"})

    fin = str(assess.get("financial_stability_rating", "Strong"))
    if fin == "Weak":
        score += w["weak_financial_stability"]
        reasons.append("Weak financial health increases risk of raw material or production stoppage.")
        breakdown.append({"factor": "Financial Stability", "impact": f"+{w['weak_financial_stability']}", "status": "Warning"})
    elif fin == "Moderate":
        score += w["moderate_financial_stability"]
        reasons.append("Moderate financial stability; recommend quarterly credit review.")
        breakdown.append({"factor": "Financial Stability", "impact": f"+{w['moderate_financial_stability']}", "status": "Watch"})
    else:
        breakdown.append({"factor": "Financial Stability", "impact": "0 (Positive)", "status": "Strong"})

    score = min(max(score, 0), 100)
    if not docs.get("mandatory_certifications") and score < RISK_CONFIG["high_risk_threshold"]:
        score = RISK_CONFIG["high_risk_threshold"]

    if score >= RISK_CONFIG["high_risk_threshold"]:
        level = "High Risk"
    elif score >= RISK_CONFIG["medium_risk_threshold"]:
        level = "Medium Risk"
    else:
        level = "Low Risk"

    if not reasons:
        reasons.append("Complete regulatory documentation (GST, License, IATF 16949/ISO 9001), strong on-time delivery, and zero quality complaints.")

    return {"risk_score": score, "risk_level": level, "reasons": reasons, "factor_breakdown": breakdown}


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_and_seed():
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_code TEXT UNIQUE,
        full_name TEXT,
        email TEXT UNIQUE,
        password_hash TEXT,
        role TEXT,
        is_active INTEGER DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS suppliers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        supplier_code TEXT UNIQUE,
        name TEXT,
        contact_person TEXT,
        contact_email TEXT,
        contact_phone TEXT,
        registration_number TEXT UNIQUE,
        category TEXT,
        location TEXT,
        approval_status TEXT,
        created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS documents (
        supplier_id INTEGER UNIQUE,
        gst_registered INTEGER DEFAULT 0,
        gst_number TEXT,
        business_license INTEGER DEFAULT 0,
        mandatory_certifications INTEGER DEFAULT 0,
        certification_details TEXT,
        verified_by TEXT
    );
    CREATE TABLE IF NOT EXISTS assessments (
        supplier_id INTEGER UNIQUE,
        delivery_capability_score INTEGER,
        on_time_delivery_rate REAL,
        quality_complaints_count INTEGER,
        quality_rating INTEGER,
        financial_stability_rating TEXT,
        meets_minimum_compliance INTEGER,
        assessor_notes TEXT
    );
    CREATE TABLE IF NOT EXISTS risk_reports (
        supplier_id INTEGER UNIQUE,
        risk_score INTEGER,
        risk_level TEXT,
        reasons TEXT
    );
    CREATE TABLE IF NOT EXISTS approval_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        supplier_id INTEGER,
        manager_id TEXT,
        previous_status TEXT,
        new_status TEXT,
        remarks TEXT,
        decided_at TEXT
    );
    """)

    if cur.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0] == 0:
        users = [
            ("ADM-001", "Ananya Sharma", "admin@automfg.com", hash_pw("Admin@123"), "Admin"),
            ("MGR-101", "Rajesh Kulkarni", "rajesh.mgr@automfg.com", hash_pw("Manager@123"), "Procurement Manager"),
            ("MGR-102", "Priya Nair", "priya.mgr@automfg.com", hash_pw("Manager@123"), "Procurement Manager"),
        ]
        cur.executemany("INSERT INTO users (user_code, full_name, email, password_hash, role) VALUES (?, ?, ?, ?, ?)", users)

        prefixes = [
            "Apex", "Bharat", "Kaveri", "Deccan", "Vanguard", "Shakti", "Precision",
            "AutoTech", "Sundaram", "Indus", "Triveni", "Omega", "Delta",
            "Sterling", "Prime", "Narmada", "Titan", "Zenith", "Astra", "Magna", "Sona"
        ]
        suffixes = {
            "Raw Materials": ["Steels & Alloys", "Castings Ltd.", "Forgings Pvt. Ltd.", "Polymers & Rubber", "Metals Corp."],
            "Spare Parts": ["Gears & Transmissions", "Brake Systems", "Axle & Chassis Works", "Fasteners Ltd.", "Suspension Components"],
            "Electronic Components": ["Automotive Electronics", "Sensor Systems", "EV Powertrains", "Harness & Wiring", "Embedded Controls"],
        }
        cities = [
            "Pune, Maharashtra", "Chennai, Tamil Nadu", "Bengaluru, Karnataka",
            "Gurugram, Haryana", "Sanand, Gujarat", "Jamshedpur, Jharkhand",
            "Hosur, Tamil Nadu", "Chakan, Maharashtra", "Pantnagar, Uttarakhand", "Sriperumbudur, Tamil Nadu"
        ]
        categories = ["Raw Materials", "Spare Parts", "Electronic Components"]
        rng = random.Random(42)
        now = datetime.now(timezone.utc).isoformat()

        for idx in range(1, 211):
            sup_code = f"SUP-{idx:03d}"
            cat = categories[idx % 3]
            name = f"{prefixes[idx % len(prefixes)]} {suffixes[cat][(idx // len(prefixes)) % 5]} ({sup_code})"
            city = cities[idx % len(cities)]
            bucket = idx % 20

            if bucket in (0, 5, 10, 15):
                gst_ok = int(bucket != 0)
                lic_ok = 1
                cert_ok = int(bucket not in (5, 15))
                min_comp = int(bucket != 10)
                deliv_cap = rng.randint(4, 6)
                otd = round(rng.uniform(70.0, 84.5), 1)
                complaints = rng.randint(3, 6)
                qual = rng.randint(4, 6)
                fin = "Weak" if bucket in (0, 10) else "Moderate"
                status = "Rejected" if bucket == 0 else ("Docs Requested" if bucket == 5 else "Pending Review")
            elif bucket in (2, 6, 9, 13, 17):
                gst_ok, lic_ok, cert_ok, min_comp = 1, 1, 1, 1
                deliv_cap = rng.randint(5, 7)
                otd = round(rng.uniform(81.5, 89.0), 1)
                complaints = rng.randint(1, 2)
                qual = rng.randint(6, 8)
                fin = "Moderate"
                status = "Pending Review" if bucket in (2, 9) else "Approved"
            else:
                gst_ok, lic_ok, cert_ok, min_comp = 1, 1, 1, 1
                deliv_cap = rng.randint(8, 10)
                otd = round(rng.uniform(92.5, 99.5), 1)
                complaints = 0
                qual = rng.randint(8, 10)
                fin = "Strong"
                status = "Approved" if idx % 3 != 0 else "Pending Review"

            cur.execute(
                "INSERT INTO suppliers (supplier_code, name, contact_person, contact_email, contact_phone, registration_number, category, location, approval_status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (sup_code, name, f"Arjun Mehta #{idx}", f"procurement.{sup_code.lower()}@vendorauto.in", f"+91-9845{idx:06d}"[:14], f"REG-AUTO-{1000+idx}", cat, city, status, now),
            )
            sup_id = cur.lastrowid
            cur.execute(
                "INSERT INTO documents VALUES (?, ?, ?, ?, ?, ?, ?)",
                (sup_id, gst_ok, f"29AABCU{1000+idx}R1Z5" if gst_ok else None, lic_ok, cert_ok, "IATF 16949:2016, ISO 9001:2015" if cert_ok else "Pending IATF 16949", "MGR-101" if (gst_ok and lic_ok and cert_ok) else None),
            )
            cur.execute(
                "INSERT INTO assessments VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (sup_id, deliv_cap, otd, complaints, qual, fin, min_comp, "Initial onboarding audit record."),
            )
            risk = evaluate_risk(
                {"gst_registered": bool(gst_ok), "business_license": bool(lic_ok), "mandatory_certifications": bool(cert_ok)},
                {"meets_minimum_compliance": bool(min_comp), "quality_complaints_count": complaints, "on_time_delivery_rate": otd, "delivery_capability_score": deliv_cap, "financial_stability_rating": fin},
            )
            cur.execute("INSERT INTO risk_reports VALUES (?, ?, ?, ?)", (sup_id, risk["risk_score"], risk["risk_level"], json.dumps(risk["reasons"])))
            if status in ("Approved", "Rejected", "Docs Requested"):
                cur.execute(
                    "INSERT INTO approval_logs (supplier_id, manager_id, previous_status, new_status, remarks, decided_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (sup_id, "MGR-101", "Pending Review", status, f"Procurement review completed: marked {status} ({risk['risk_level']}).", now),
                )

    conn.commit()
    conn.close()


def serialize_supplier(conn, s_row) -> dict:
    sid = s_row["id"]
    doc = conn.execute("SELECT * FROM documents WHERE supplier_id = ?", (sid,)).fetchone()
    assess = conn.execute("SELECT * FROM assessments WHERE supplier_id = ?", (sid,)).fetchone()
    rep = conn.execute("SELECT * FROM risk_reports WHERE supplier_id = ?", (sid,)).fetchone()
    logs = conn.execute("SELECT * FROM approval_logs WHERE supplier_id = ? ORDER BY id DESC", (sid,)).fetchall()

    breakdown = []
    if doc and assess:
        ev = evaluate_risk(
            {"gst_registered": bool(doc["gst_registered"]), "business_license": bool(doc["business_license"]), "mandatory_certifications": bool(doc["mandatory_certifications"])},
            {"meets_minimum_compliance": bool(assess["meets_minimum_compliance"]), "quality_complaints_count": assess["quality_complaints_count"], "on_time_delivery_rate": assess["on_time_delivery_rate"], "delivery_capability_score": assess["delivery_capability_score"], "financial_stability_rating": assess["financial_stability_rating"]},
        )
        breakdown = ev["factor_breakdown"]

    return {
        "id": sid,
        "supplier_code": s_row["supplier_code"],
        "name": s_row["name"],
        "contact_person": s_row["contact_person"],
        "contact_email": s_row["contact_email"],
        "contact_phone": s_row["contact_phone"],
        "registration_number": s_row["registration_number"],
        "category": s_row["category"],
        "location": s_row["location"],
        "approval_status": s_row["approval_status"],
        "documents": {
            "gst_registered": bool(doc["gst_registered"]) if doc else False,
            "gst_number": doc["gst_number"] if doc else "",
            "business_license": bool(doc["business_license"]) if doc else False,
            "mandatory_certifications": bool(doc["mandatory_certifications"]) if doc else False,
            "certification_details": doc["certification_details"] if doc else "",
        },
        "assessment": dict(assess) if assess else None,
        "risk_report": {
            "risk_score": rep["risk_score"],
            "risk_level": rep["risk_level"],
            "reasons": json.loads(rep["reasons"]),
            "factor_breakdown": breakdown,
        } if rep else {"risk_score": None, "risk_level": "Not Assessed", "reasons": ["Awaiting assessment."], "factor_breakdown": []},
        "approval_logs": [dict(l) for l in logs],
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send_json(self, code: int, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def _auth_user(self):
        auth = self.headers.get("Authorization", "").replace("Bearer ", "").strip()
        return ACTIVE_SESSIONS.get(auth)

    def _serve_file(self, filepath: str, content_type: str):
        with open(filepath, "rb") as f:
            content = f.read()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/":
            return self._serve_file("frontend/static/index.html", "text/html")
        if path == "/static/app.js":
            return self._serve_file("frontend/static/app.js", "application/javascript")
        if path == "/static/styles.css":
            return self._serve_file("frontend/static/styles.css", "text/css")

        user = self._auth_user()
        if not user:
            return self._send_json(401, {"detail": "Not authenticated."})

        conn = get_conn()
        try:
            if path == "/api/auth/users":
                if user["role"] != "Admin":
                    return self._send_json(403, {"detail": "Admin only."})
                rows = conn.execute("SELECT user_code, full_name, email, role, is_active FROM users").fetchall()
                return self._send_json(200, [dict(r) for r in rows])

            if path == "/api/auth/risk-config":
                return self._send_json(200, RISK_CONFIG)

            if path == "/api/suppliers/stats":
                sups = conn.execute("SELECT * FROM suppliers").fetchall()
                reps = {r["supplier_id"]: r for r in conn.execute("SELECT * FROM risk_reports").fetchall()}
                total = len(sups)
                approved = sum(1 for s in sups if s["approval_status"] == "Approved")
                pending = sum(1 for s in sups if s["approval_status"] in ("Pending", "Pending Review", "Docs Requested"))
                high_r = sum(1 for s in sups if reps.get(s["id"]) and reps[s["id"]]["risk_level"] == "High Risk")
                med_r = sum(1 for s in sups if reps.get(s["id"]) and reps[s["id"]]["risk_level"] == "Medium Risk")
                low_r = sum(1 for s in sups if reps.get(s["id"]) and reps[s["id"]]["risk_level"] == "Low Risk")

                by_cat = {}
                for cat in ("Raw Materials", "Spare Parts", "Electronic Components"):
                    c_sups = [s for s in sups if s["category"] == cat]
                    by_cat[cat] = {
                        "total": len(c_sups),
                        "high_risk": sum(1 for s in c_sups if reps.get(s["id"]) and reps[s["id"]]["risk_level"] == "High Risk"),
                        "approved": sum(1 for s in c_sups if s["approval_status"] == "Approved"),
                    }

                alerts = [
                    serialize_supplier(conn, s)
                    for s in sorted(sups, key=lambda x: x["id"], reverse=True)
                    if reps.get(s["id"]) and reps[s["id"]]["risk_level"] == "High Risk" and s["approval_status"] != "Rejected"
                ][:6]

                return self._send_json(200, {
                    "total_suppliers": total,
                    "approved_suppliers": approved,
                    "pending_suppliers": pending,
                    "high_risk_suppliers": high_r,
                    "medium_risk_suppliers": med_r,
                    "low_risk_suppliers": low_r,
                    "by_category": by_cat,
                    "high_risk_alerts": alerts,
                })

            if path == "/api/suppliers":
                search = qs.get("search", [""])[0].strip().lower()
                cat = qs.get("category", ["All"])[0]
                risk_lvl = qs.get("risk_level", ["All"])[0]
                status = qs.get("approval_status", ["All"])[0]

                sups = conn.execute("SELECT * FROM suppliers ORDER BY id DESC").fetchall()
                items = []
                for s in sups:
                    if search and search not in s["name"].lower() and search not in s["supplier_code"].lower() and search not in s["registration_number"].lower() and search not in s["location"].lower():
                        continue
                    if cat != "All" and s["category"] != cat:
                        continue
                    if status != "All" and s["approval_status"] != status:
                        continue
                    ser = serialize_supplier(conn, s)
                    if risk_lvl != "All" and ser["risk_report"]["risk_level"] != risk_lvl:
                        continue
                    items.append(ser)
                return self._send_json(200, {"count": len(items), "items": items})

            if path.startswith("/api/suppliers/"):
                code = path.split("/")[-1]
                s = conn.execute("SELECT * FROM suppliers WHERE supplier_code = ?", (code,)).fetchone()
                if not s:
                    return self._send_json(404, {"detail": "Supplier not found."})
                return self._send_json(200, serialize_supplier(conn, s))

            return self._send_json(404, {"detail": "Not found"})
        finally:
            conn.close()

    def do_POST(self):
        path = urlparse(self.path).path
        data = self._read_json()
        conn = get_conn()
        try:
            if path == "/api/auth/login":
                email = data.get("email", "").strip().lower()
                pw = data.get("password", "")
                u = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
                if not u or u["password_hash"] != hash_pw(pw):
                    return self._send_json(401, {"detail": "Invalid email or password."})
                token = secrets.token_hex(24)
                profile = {"user_code": u["user_code"], "full_name": u["full_name"], "email": u["email"], "role": u["role"]}
                ACTIVE_SESSIONS[token] = profile
                return self._send_json(200, {"access_token": token, "user": profile})

            user = self._auth_user()
            if not user:
                return self._send_json(401, {"detail": "Not authenticated."})

            if path == "/api/suppliers":
                cnt = conn.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0] + 1
                code = f"SUP-{cnt:03d}"
                now = datetime.now(timezone.utc).isoformat()
                conn.execute(
                    "INSERT INTO suppliers (supplier_code, name, contact_person, contact_email, contact_phone, registration_number, category, location, approval_status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (code, data["name"], data["contact_person"], data["contact_email"], data["contact_phone"], data["registration_number"], data["category"], data["location"], "Pending", now),
                )
                sid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
                conn.execute("INSERT INTO documents (supplier_id) VALUES (?)", (sid,))
                conn.commit()
                s = conn.execute("SELECT * FROM suppliers WHERE id = ?", (sid,)).fetchone()
                return self._send_json(200, serialize_supplier(conn, s))

            if path.startswith("/api/suppliers/") and path.endswith("/assessment"):
                code = path.split("/")[3]
                s = conn.execute("SELECT * FROM suppliers WHERE supplier_code = ?", (code,)).fetchone()
                if not s:
                    return self._send_json(404, {"detail": "Supplier not found."})
                sid = s["id"]
                conn.execute(
                    "INSERT OR REPLACE INTO assessments VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (sid, int(data["delivery_capability_score"]), float(data["on_time_delivery_rate"]), int(data["quality_complaints_count"]), int(data["quality_rating"]), data["financial_stability_rating"], int(bool(data["meets_minimum_compliance"])), data.get("assessor_notes", "")),
                )
                doc = conn.execute("SELECT * FROM documents WHERE supplier_id = ?", (sid,)).fetchone()
                risk = evaluate_risk(
                    {"gst_registered": bool(doc["gst_registered"]), "business_license": bool(doc["business_license"]), "mandatory_certifications": bool(doc["mandatory_certifications"])},
                    data,
                )
                conn.execute("INSERT OR REPLACE INTO risk_reports VALUES (?, ?, ?, ?)", (sid, risk["risk_score"], risk["risk_level"], json.dumps(risk["reasons"])))
                conn.execute("UPDATE suppliers SET approval_status = 'Pending Review' WHERE id = ?", (sid,))
                conn.commit()
                s = conn.execute("SELECT * FROM suppliers WHERE id = ?", (sid,)).fetchone()
                return self._send_json(200, serialize_supplier(conn, s))

            return self._send_json(404, {"detail": "Not found"})
        finally:
            conn.close()

    def do_PUT(self):
        path = urlparse(self.path).path
        data = self._read_json()
        user = self._auth_user()
        if not user:
            return self._send_json(401, {"detail": "Not authenticated."})

        conn = get_conn()
        try:
            if path == "/api/auth/risk-config":
                if user["role"] != "Admin":
                    return self._send_json(403, {"detail": "Admin only."})
                RISK_CONFIG["medium_risk_threshold"] = int(data["medium_risk_threshold"])
                RISK_CONFIG["high_risk_threshold"] = int(data["high_risk_threshold"])
                return self._send_json(200, {"message": "Updated", "config": RISK_CONFIG})

            if path.startswith("/api/suppliers/") and path.endswith("/documents"):
                code = path.split("/")[3]
                s = conn.execute("SELECT * FROM suppliers WHERE supplier_code = ?", (code,)).fetchone()
                if not s:
                    return self._send_json(404, {"detail": "Supplier not found."})
                sid = s["id"]
                conn.execute(
                    "UPDATE documents SET gst_registered = ?, gst_number = ?, business_license = ?, mandatory_certifications = ?, certification_details = ?, verified_by = ? WHERE supplier_id = ?",
                    (int(bool(data["gst_registered"])), data.get("gst_number"), int(bool(data["business_license"])), int(bool(data["mandatory_certifications"])), data.get("certification_details"), user["user_code"], sid),
                )
                assess = conn.execute("SELECT * FROM assessments WHERE supplier_id = ?", (sid,)).fetchone()
                if assess:
                    risk = evaluate_risk(data, dict(assess))
                    conn.execute("INSERT OR REPLACE INTO risk_reports VALUES (?, ?, ?, ?)", (sid, risk["risk_score"], risk["risk_level"], json.dumps(risk["reasons"])))
                conn.commit()
                s = conn.execute("SELECT * FROM suppliers WHERE id = ?", (sid,)).fetchone()
                return self._send_json(200, serialize_supplier(conn, s))

            return self._send_json(404, {"detail": "Not found"})
        finally:
            conn.close()

    def do_PATCH(self):
        path = urlparse(self.path).path
        data = self._read_json()
        user = self._auth_user()
        if not user:
            return self._send_json(401, {"detail": "Not authenticated."})

        conn = get_conn()
        try:
            if path.startswith("/api/suppliers/") and path.endswith("/decision"):
                code = path.split("/")[3]
                s = conn.execute("SELECT * FROM suppliers WHERE supplier_code = ?", (code,)).fetchone()
                if not s:
                    return self._send_json(404, {"detail": "Supplier not found."})
                sid = s["id"]
                prev = s["approval_status"]
                new_st = data["decision"]
                conn.execute("UPDATE suppliers SET approval_status = ? WHERE id = ?", (new_st, sid))
                conn.execute(
                    "INSERT INTO approval_logs (supplier_id, manager_id, previous_status, new_status, remarks, decided_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (sid, f"{user['full_name']} ({user['user_code']})", prev, new_st, data["remarks"], datetime.now(timezone.utc).isoformat()),
                )
                conn.commit()
                s = conn.execute("SELECT * FROM suppliers WHERE id = ?", (sid,)).fetchone()
                return self._send_json(200, serialize_supplier(conn, s))

            return self._send_json(404, {"detail": "Not found"})
        finally:
            conn.close()


if __name__ == "__main__":
    init_and_seed()
    print("AutoGuard SRM running cleanly at http://127.0.0.1:8000 (Press Ctrl+C to stop)")
    server = ThreadingHTTPServer(("127.0.0.1", 8000), Handler)
    server.serve_forever()
