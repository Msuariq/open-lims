import sqlite3
import os
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), "lims.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        # 1. Diagnostic Lab Results Table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS lab_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sample_id TEXT UNIQUE NOT NULL,
                patient_initials TEXT NOT NULL,
                age INTEGER NOT NULL,
                sex TEXT NOT NULL,
                hb_g_dl REAL NOT NULL,
                wbc_10e9_l REAL NOT NULL,
                platelets_10e9_l REAL NOT NULL,
                malaria_rdt TEXT NOT NULL,
                clinical_flag TEXT NOT NULL,
                severity TEXT NOT NULL,
                status TEXT DEFAULT 'Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 2. Hospital Blood Inventory Table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS blood_inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                facility_name TEXT NOT NULL,
                district TEXT NOT NULL,
                blood_group TEXT NOT NULL,
                component TEXT NOT NULL,
                units_available INTEGER NOT NULL,
                contact_phone TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 3. Voluntary Blood Donors Table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS blood_donors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                donor_code TEXT UNIQUE NOT NULL,
                initials TEXT NOT NULL,
                blood_group TEXT NOT NULL,
                zone TEXT NOT NULL,
                last_donation_date TEXT NOT NULL,
                phone TEXT NOT NULL
            )
        """)

        # Seed Diagnostic Cases
        if conn.execute("SELECT COUNT(*) FROM lab_results").fetchone()[0] == 0:
            seed_samples = [
                ("ACC-2026-001", "A.K.", 34, "M", 14.8, 6.4, 245, "Negative"),
                ("ACC-2026-002", "E.M.", 6, "F", 5.8, 15.2, 92, "Positive"),
                ("ACC-2026-003", "K.B.", 28, "F", 10.9, 8.1, 180, "Positive"),
                ("ACC-2026-004", "Y.O.", 52, "M", 13.6, 33.4, 42, "Negative"),
            ]
            for sid, init, age, sex, hb, wbc, plt, mal in seed_samples:
                flag, severity = evaluate_clinical_results(sex, hb, wbc, plt, mal)
                status = "Verified" if sid == "ACC-2026-001" else "Pending"
                conn.execute("""
                    INSERT INTO lab_results 
                    (sample_id, patient_initials, age, sex, hb_g_dl, wbc_10e9_l, platelets_10e9_l, malaria_rdt, clinical_flag, severity, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (sid, init, age, sex, hb, wbc, plt, mal, flag, severity, status))

        # Seed Regional Hospital Blood Stock
        if conn.execute("SELECT COUNT(*) FROM blood_inventory").fetchone()[0] == 0:
            seed_stock = [
                ("Legon Hospital Blood Bank", "Ayawaso West", "O-", "Packed Red Cells", 0, "+233-30-250-0001"),
                ("Legon Hospital Blood Bank", "Ayawaso West", "O+", "Whole Blood", 4, "+233-30-250-0001"),
                ("Greater Accra Regional (Ridge)", "Osu Klottey", "O-", "Packed Red Cells", 3, "+233-30-222-8382"),
                ("Greater Accra Regional (Ridge)", "Osu Klottey", "B+", "Whole Blood", 6, "+233-30-222-8382"),
                ("Madina Polyclinic Kekele", "La Nkwantanang", "A+", "Whole Blood", 1, "+233-30-251-4410"),
                ("37 Military Hospital Blood Bank", "Ayawaso East", "O-", "Whole Blood", 5, "+233-30-277-6111"),
            ]
            conn.executemany("""
                INSERT INTO blood_inventory (facility_name, district, blood_group, component, units_available, contact_phone)
                VALUES (?, ?, ?, ?, ?, ?)
            """, seed_stock)

        # Seed Voluntary Donors
        if conn.execute("SELECT COUNT(*) FROM blood_donors").fetchone()[0] == 0:
            today = datetime.now()
            d_eligible_1 = (today - timedelta(days=120)).strftime("%Y-%m-%d")
            d_eligible_2 = (today - timedelta(days=200)).strftime("%Y-%m-%d")
            d_deferred = (today - timedelta(days=45)).strftime("%Y-%m-%d")
            seed_donors = [
                ("DNR-101", "K.A.", "O-", "East Legon", d_eligible_1, "+233244000111"),
                ("DNR-102", "N.T.", "O-", "Dzorwulu", d_deferred, "+233208000222"),
                ("DNR-103", "S.M.", "O+", "Madina", d_eligible_2, "+233554000333"),
                ("DNR-104", "E.D.", "B+", "Shiashie", d_eligible_1, "+233249000444"),
            ]
            conn.executemany("""
                INSERT INTO blood_donors (donor_code, initials, blood_group, zone, last_donation_date, phone)
                VALUES (?, ?, ?, ?, ?, ?)
            """, seed_donors)


def evaluate_clinical_results(sex, hb, wbc, plt, malaria):
    flags = []
    severity = "normal"

    hb_low = 13.5 if sex == "M" else 12.0
    hb_high = 17.5 if sex == "M" else 15.5
    if hb < 7.0:
        flags.append("CRITICAL LOW Hb (Severe Anemia)")
        severity = "critical"
    elif hb < hb_low:
        flags.append("LOW Hb")
        if severity != "critical":
            severity = "abnormal"
    elif hb > hb_high:
        flags.append("HIGH Hb")
        if severity != "critical":
            severity = "abnormal"

    if wbc < 2.0:
        flags.append("CRITICAL LOW WBC")
        severity = "critical"
    elif wbc < 4.0:
        flags.append("LOW WBC")
        if severity != "critical":
            severity = "abnormal"
    elif wbc > 30.0:
        flags.append("CRITICAL HIGH WBC")
        severity = "critical"
    elif wbc > 11.0:
        flags.append("HIGH WBC")
        if severity != "critical":
            severity = "abnormal"

    if plt < 50:
        flags.append("CRITICAL THROMBOCYTOPENIA")
        severity = "critical"
    elif plt < 150:
        flags.append("LOW Platelets")
        if severity != "critical":
            severity = "abnormal"
    elif plt > 450:
        flags.append("HIGH Platelets")
        if severity != "critical":
            severity = "abnormal"

    if malaria == "Positive":
        flags.append("MALARIA RDT POSITIVE")
        if severity != "critical":
            severity = "abnormal"

    return (" | ".join(flags) if flags else "NORMAL", severity)


@app.route("/")
def index():
    return render_template("index.html")


# --- DIAGNOSTIC LAB ROUTES ---
@app.route("/api/results", methods=["GET"])
def get_results():
    query = request.args.get("q", "").strip()
    with get_db() as conn:
        if query:
            rows = conn.execute(
                "SELECT * FROM lab_results WHERE sample_id LIKE ? OR patient_initials LIKE ? ORDER BY id DESC",
                (f"%{query}%", f"%{query}%"),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM lab_results ORDER BY id DESC").fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/api/results", methods=["POST"])
def add_result():
    data = request.json
    try:
        hb = float(data["hb_g_dl"])
        wbc = float(data["wbc_10e9_l"])
        plt = float(data["platelets_10e9_l"])
        sex = data["sex"]
        malaria = data["malaria_rdt"]
        flag, severity = evaluate_clinical_results(sex, hb, wbc, plt, malaria)

        with get_db() as conn:
            conn.execute("""
                INSERT INTO lab_results 
                (sample_id, patient_initials, age, sex, hb_g_dl, wbc_10e9_l, platelets_10e9_l, malaria_rdt, clinical_flag, severity)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data["sample_id"].strip(),
                data["patient_initials"].strip().upper(),
                int(data["age"]),
                sex,
                hb,
                wbc,
                plt,
                malaria,
                flag,
                severity,
            ))
        return jsonify({"status": "saved", "clinical_flag": flag}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "Sample ID already exists."}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/results/<int:result_id>/verify", methods=["POST"])
def verify_result(result_id):
    with get_db() as conn:
        conn.execute("UPDATE lab_results SET status = 'Verified' WHERE id = ?", (result_id,))
    return jsonify({"status": "verified"})


# --- BLOOD BANK & DONOR ROUTES ---
@app.route("/api/blood-bank", methods=["GET"])
def get_blood_bank():
    bg = request.args.get("blood_group", "").strip()
    with get_db() as conn:
        if bg:
            stock = conn.execute(
                "SELECT * FROM blood_inventory WHERE blood_group = ? ORDER BY units_available DESC",
                (bg,),
            ).fetchall()
            donors = conn.execute(
                "SELECT * FROM blood_donors WHERE blood_group = ? ORDER BY last_donation_date ASC",
                (bg,),
            ).fetchall()
        else:
            stock = conn.execute("SELECT * FROM blood_inventory ORDER BY units_available ASC").fetchall()
            donors = conn.execute("SELECT * FROM blood_donors ORDER BY last_donation_date ASC").fetchall()

    # Calculate 90-day clinical deferral eligibility for each donor
    today = datetime.now().date()
    donor_list = []
    for d in donors:
        d_dict = dict(d)
        last_date = datetime.strptime(d["last_donation_date"], "%Y-%m-%d").date()
        days_since = (today - last_date).days
        d_dict["days_since"] = days_since
        d_dict["eligible"] = days_since >= 90
        d_dict["days_remaining"] = max(0, 90 - days_since)
        donor_list.append(d_dict)

    return jsonify({
        "inventory": [dict(s) for s in stock],
        "donors": donor_list
    })


@app.route("/api/blood-bank/stock", methods=["POST"])
def add_blood_stock():
    data = request.json
    with get_db() as conn:
        conn.execute("""
            INSERT INTO blood_inventory (facility_name, district, blood_group, component, units_available, contact_phone)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            data["facility_name"].strip(),
            data["district"].strip(),
            data["blood_group"],
            data["component"],
            int(data["units_available"]),
            data["contact_phone"].strip(),
        ))
    return jsonify({"status": "added"}), 201


@app.route("/api/blood-bank/donors", methods=["POST"])
def add_blood_donor():
    data = request.json
    try:
        with get_db() as conn:
            conn.execute("""
                INSERT INTO blood_donors (donor_code, initials, blood_group, zone, last_donation_date, phone)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                data["donor_code"].strip().upper(),
                data["initials"].strip().upper(),
                data["blood_group"],
                data["zone"].strip(),
                data["last_donation_date"],
                data["phone"].strip(),
            ))
        return jsonify({"status": "registered"}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "Donor Code already exists."}), 400


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
