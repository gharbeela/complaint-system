"""Run once:  python seed.py   -> creates DB, tables and fictional test data."""
import random
from datetime import datetime, timedelta
from db import init_db, execute, fetch_one, fetch_all
import auth
import complaints as cm

DEPARTMENTS = ["Academic Affairs", "Transport", "Hostel Management", "Library", "IT Services",
               "Examination Cell", "Accounts & Admissions"]

TEMPLATES = [
    ("Bus is always late", "The university bus arrives very late every morning and we miss our first lecture.", "Transport", "Transport"),
    ("Bus route problem", "The bus route skips our stop and the driver refuses to wait for students.", "Transport", "Transport"),
    ("WiFi very slow", "The wifi internet in the labs is very slow and keeps disconnecting during class.", "Internet/IT", "IT Services"),
    ("Portal not working", "The student portal and LMS server is down again, I cannot submit my assignment.", "Internet/IT", "IT Services"),
    ("Hostel mess food quality", "The mess food in the hostel is bad and the warden does not respond to complaints.", "Hostel", "Hostel Management"),
    ("Hostel room water issue", "There is no water in our hostel room since three days and laundry is also closed.", "Hostel", "Hostel Management"),
    ("Library books missing", "The library does not have the required course books and the librarian says no budget.", "Library", "Library"),
    ("Library timing", "The library closes too early, please extend reading hours before exams.", "Library", "Library"),
    ("Result delayed", "The midterm exam result is delayed and marks are not uploaded on the portal.", "Examination", "Examination Cell"),
    ("Datesheet clash", "Two final exam papers are on the same day in the datesheet.", "Examination", "Examination Cell"),
    ("Fee challan error", "My fee challan shows the wrong amount and the accounts office is not helping.", "Administration", "Accounts & Admissions"),
    ("Timetable change", "The class timetable keeps changing without notice and attendance is affected.", "Academics", "Academic Affairs"),
    ("Lab equipment", "Computers in the lab are old and the lab instructor is often absent.", "Academics", "Academic Affairs"),
    ("Suggestion: more buses", "Please add more buses on the Rawalpindi route, they are too crowded.", "Transport", "Transport"),
]


def main():
    init_db()
    for d in DEPARTMENTS:
        if not fetch_one("SELECT id FROM departments WHERE name=%s", (d,)):
            execute("INSERT INTO departments (name) VALUES (%s)", (d,))
    dep = {d["name"]: d["id"] for d in fetch_all("SELECT * FROM departments")}

    auth.add_user("admin", "System Administrator", "admin@bahria.edu.pk", "admin123", "Administrator")
    for lid, name, d in [("staff1", "Mr. Ahmed Khan", "Transport"), ("staff2", "Ms. Sara Ali", "IT Services"),
                         ("staff3", "Mr. Usman Raza", "Hostel Management"), ("staff4", "Ms. Hina Malik", "Examination Cell")]:
        auth.add_user(lid, name, f"{lid}@bahria.edu.pk", "staff123", "Staff", dep[d])
    students = [("01-136252-018", "Gharbeela Adnan Hashmi"), ("01-136252-020", "Javaria Abbas"),
                ("01-136252-053", "Adeeba Waheed"), ("01-136252-101", "Test Student")]
    for lid, name in students:
        auth.add_user(lid, name, "", "student123", "Student")

    random.seed(1)
    stu = [u["id"] for u in fetch_all("SELECT id FROM users WHERE role='Student'")]
    staff = [u["id"] for u in fetch_all("SELECT id FROM users WHERE role='Staff'")]
    for _ in range(45):
        subj, desc, cat, d = random.choice(TEMPLATES)
        kind = "Suggestion" if subj.startswith("Suggestion") else random.choice(["Complaint"] * 4 + ["Feedback"])
        ok, ref = cm.submit(random.choice(stu), kind, subj, desc, cat, dep[d])
        cid = int(ref[-4:])
        created = datetime.now() - timedelta(days=random.randint(0, 120), hours=random.randint(0, 20))
        status = random.choice(cm.STATUSES)
        resolved = created + timedelta(days=random.randint(1, 15)) if status == "Resolved" else None
        execute("UPDATE complaints SET created_at=%s,status=%s,resolved_at=%s,assigned_to=%s WHERE id=%s",
                (created, status, resolved, random.choice(staff) if status != "Submitted" else None, cid))
    print("Done. Logins -> admin/admin123 | staff1/staff123 | 01-136252-018/student123")


if __name__ == "__main__":
    main()
