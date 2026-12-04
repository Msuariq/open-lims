import sqlite3
import os
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), "lims.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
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
        # Seed realistic sample cases if database is empty (helpful for live demo)
        count = conn.execute("SELECT COUNT(*) FROM lab_results").fetchone()[0]
        if count == 0:
            seed_samples = [
                ("KMA-2026-001", "A.K.", 34, "M", 14.8, 6.4, 245, "Negative"),
                ("KMA-2026-002", "E.M.", 6, "F", 6.1, 15.2, 92, "Positive"),
                ("KMA-2026-003", "K.B.", 28, "F", 10.9, 8.1, 180, "Positive"),
                ("KMA-2026-004", "Y.O.", 52, "M", 13.6, 33.4, 42, "Negative"),
            ]
            for sid, init, age, sex, hb, wbc, plt, mal in seed_samples:
                flag, severity = evaluate_clinical_results(sex, hb, wbc, plt, mal)
                status = "Verified" if sid == "KMA-2026-001" else "Pending"
                conn.execute("""
                    INSERT INTO lab_results 
                    (sample_id, patient_initials, age, sex, hb_g_dl, wbc_10e9_l, platelets_10e9_l, malaria_rdt, clinical_flag, severity, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (sid, init, age, sex, hb, wbc, plt, mal, flag, severity, status))


def evaluate_clinical_results(sex, hb, wbc, plt, malaria):
    flags = []
    severity = "normal"

    # Hemoglobin (g/dL): Male (13.5-17.5), Female (12.0-15.5)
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

    # WBC (x 10^9/L): Normal (4.0 - 11.0)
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

    # Platelets (x 10^9/L): Normal (150 - 450)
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

    # Malaria RDT
    if malaria == "Positive":
        flags.append("MALARIA RDT POSITIVE")
        if severity != "critical":
            severity = "abnormal"

    return (" | ".join(flags) if flags else "NORMAL", severity)


@app.route("/")
def index():
    return render_template("index.html")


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


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
