# open-lims
Open-source, offline-first Laboratory Information Management System (LIMS) built in Node.js and python for under-resourced clinical laboratories.
## Tech Stack
- **Backend:** Python (FastAPI / Flask)
- **Database:** Embedded SQLite (`lims.db`) for zero-configuration offline storage
- **Frontend:** Lightweight HTML/CSS/JS (zero external CDN dependencies)

## Quick Start (Run Locally)
```bash
git clone https://github.com
cd open-lims
pip install -r requirements.txt
python app.py
```
Open `http://localhost:8000` in any web browser.
