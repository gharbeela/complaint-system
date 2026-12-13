# University Student Feedback, Complaint & Service Quality Management System
Bahria University - Programming for AI semester project (Streamlit + MySQL + Pandas + Matplotlib)

## Setup
1. Install Python 3.10+ and MySQL Server (keep it running).
2. `pip install -r requirements.txt`
3. Set your MySQL password (only if root has one):
   - Windows CMD: `set DB_PASSWORD=yourpassword`   | PowerShell: `$env:DB_PASSWORD="yourpassword"`
4. `python seed.py`        (creates database, tables and fictional test data)
5. `streamlit run app.py`

## Demo logins
| Role | Login ID | Password |
|---|---|---|
| Administrator | admin | admin123 |
| Staff | staff1 | staff123 |
| Student | 01-136252-018 | student123 |
