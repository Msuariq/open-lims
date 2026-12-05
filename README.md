# OpenLIMS + BloodLink — Offline-First Clinical Laboratory & Emergency Blood Network

**Live Demo:** https://open-lims.onrender.com/
*(Note: Hosted on Render's free tier; please allow ~30 seconds for initial server cold-start on first visit.)*

**OpenLIMS + BloodLink** is an open-source, offline-first Laboratory Information Management System (LIMS) and regional blood-shortage exchange designed for peripheral clinics and community diagnostic laboratories operating with unreliable internet or power.

---

## The Problem
Commercial LIMS platforms lock basic diagnostic safety workflows behind expensive cloud subscriptions and require constant high-speed internet. As a result, many community laboratories rely on paper ledgers—leading to:
- **Delayed critical-value alerts** (e.g., severe pediatric malaria anemia or critical thrombocytopenia).
- **Transcription errors** and lack of standardized post-analytical verification.
- **Preventable blood-shortage fatalities**, where nearby clinics or eligible voluntary donors have no real-time visibility into urgent ABO/Rh stock deficits.

## Solution
Built in Python (Flask) and embedded SQLite (`lims.db`), **OpenLIMS + BloodLink** runs locally on any clinic computer or low-cost mini-PC with **zero internet dependency**, keeping sensitive patient health records on-site while automating life-saving clinical workflows.

---

## Key Features (MVP Prototype)

### 1. Offline-First Diagnostic LIMS
- **Zero-Cloud Architecture:** Runs completely offline using local SQLite storage with zero external CDN dependencies.
- **Privacy-Preserving Intake:** Logs specimens using unique Accession IDs and patient initials rather than exposed full identities.
- **Automated Clinical Flagging:** Evaluates Complete Blood Count (Hemoglobin, WBC, Platelets) and Malaria RDT results against sex-specific reference intervals, immediately flagging **Abnormal** and **Critical/Panic** values.
- **Post-Analytical Verification:** Two-tier workflow separating `Pending` bench entry from `Verified` authorization by a Medical Laboratory Scientist.
- **One-Click Printable Lab Reports:** Generates clean, standardized clinical laboratory slips ready for print or PDF export.

### 2. BloodLink — Inter-Hospital & Voluntary Donor Exchange
- **LIMS-to-Blood Bank Auto-Trigger:** Whenever a CBC entry triggers `CRITICAL LOW Hb (< 7.0 g/dL)`, a one-click **`Match Emergency Blood`** alert links the bench scientist directly to matching regional inventory and eligible donors.
- **Inter-Hospital Stock Visibility:** Tracks screened blood units across participating facilities by ABO/Rh group and component (`Packed Red Cells`, `Whole Blood`, `FFP`), highlighting `SHORTAGE` thresholds (`<= 1 unit`).
- **90-Day Clinical Deferral Lock:** Automatically calculates days since each voluntary donor's last donation, hiding contact details and blocking callouts for donors under the 90-day clinical recovery window.
- **One-Click Emergency Broadcast:** Generates standardized SMS/WhatsApp appeal messages for matched, eligible local donors.

---

## Quick Start (Run Locally)

```bash
git clone https://github.com/[YOUR-USERNAME]/open-lims.git
cd open-lims
pip install -r requirements.txt
python app.py
```

Open `http://localhost:8000` in any web browser. The application automatically initializes a local SQLite database (`lims.db`) pre-seeded with sample clinical and blood-bank records for immediate evaluation.

---

## 12-Month Fellowship Roadmap (2027–2028)
1. **Direct Analyzer Interfacing:** Add HL7/ASTM serial-port listeners (`pyserial`) to pull results directly from hematology and chemistry analyzers.
2. **Encrypted Peer-to-Peer Sync:** Implement end-to-end encrypted intermittent syncing so district hospitals can share anonymized blood-stock counts and AMR surveillance data without a central cloud dependency.
3. **Expanded Clinical Modules:** Add Internal Quality Control (Westgard rules), Microbiology/Antimicrobial Resistance (WHONET export), and Sickling/Urinalysis panels.
4. **Clinic Pilot & Open Documentation:** Pilot-test across peripheral laboratories in Ghana and publish open deployment guides for community health facilities.

5. ## Author & License
- **Principal Investigator & Clinical Architect:** Dr.Mohammed Suariq M., Doctor of Medical Laboratory Science (DMLS)
- **License:** Released under the [MIT License](LICENSE).


---
