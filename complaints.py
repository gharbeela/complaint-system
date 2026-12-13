"""Complaint submission, searching, assignment, status updates and history."""
from datetime import datetime
import pandas as pd
from db import fetch_all, fetch_one, execute

STATUSES = ["Submitted", "Under Review", "In Progress", "Resolved", "Rejected"]
KINDS = ["Complaint", "Feedback", "Suggestion"]
CLOSED = ["Resolved", "Rejected"]


def validate_submission(student_id, subject, description, department_id):
    errors = []
    if not fetch_one("SELECT id FROM users WHERE id=%s AND role='Student' AND is_active=1", (student_id,)):
        errors.append("Invalid student ID.")
    if not subject.strip():
        errors.append("Subject cannot be empty.")
    if len(description.strip()) < 10:
        errors.append("Description is required (at least 10 characters).")
    if not department_id:
        errors.append("Please select a department.")
    return errors


def submit(student_id, kind, subject, description, category, department_id):
    errors = validate_submission(student_id, subject, description, department_id)
    if errors:
        return False, errors
    cid = execute(
        "INSERT INTO complaints (student_id,kind,subject,description,category,department_id,status) "
        "VALUES (%s,%s,%s,%s,%s,%s,'Submitted')",
        (student_id, kind, subject.strip(), description.strip(), category, department_id))
    ref = f"CMP-{datetime.now():%Y%m%d}-{cid:04d}"
    execute("UPDATE complaints SET ref_no=%s WHERE id=%s", (ref, cid))
    execute("INSERT INTO complaint_history (complaint_id,changed_by,old_status,new_status,note) "
            "VALUES (%s,%s,NULL,'Submitted','Submitted by student')", (cid, student_id))
    return True, ref


def search(student_id=None, department=None, category=None, status=None,
           date_from=None, date_to=None, keyword=None):
    sql = """SELECT c.id, c.ref_no, c.kind, c.subject, c.description, c.category, c.status,
                    c.created_at, c.resolved_at, s.name AS student, s.login_id AS student_login,
                    d.name AS department, a.name AS assigned_to
             FROM complaints c
             JOIN users s ON c.student_id=s.id
             LEFT JOIN departments d ON c.department_id=d.id
             LEFT JOIN users a ON c.assigned_to=a.id WHERE 1=1"""
    params = []
    if student_id:
        sql += " AND c.student_id=%s"; params.append(student_id)
    if department and department != "All":
        sql += " AND d.name=%s"; params.append(department)
    if category and category != "All":
        sql += " AND c.category=%s"; params.append(category)
    if status and status != "All":
        sql += " AND c.status=%s"; params.append(status)
    if date_from:
        sql += " AND DATE(c.created_at)>=%s"; params.append(date_from)
    if date_to:
        sql += " AND DATE(c.created_at)<=%s"; params.append(date_to)
    if keyword:
        sql += " AND (c.subject LIKE %s OR c.description LIKE %s OR c.ref_no LIKE %s)"
        params += [f"%{keyword}%"] * 3
    sql += " ORDER BY c.created_at DESC"
    df = pd.DataFrame(fetch_all(sql, tuple(params)))
    if df.empty:
        return df
    df["created_at"] = pd.to_datetime(df["created_at"])
    df["resolved_at"] = pd.to_datetime(df["resolved_at"])
    return df


def history(cid):
    return pd.DataFrame(fetch_all(
        "SELECT h.created_at AS time, h.old_status, h.new_status, h.note, u.name AS changed_by "
        "FROM complaint_history h LEFT JOIN users u ON h.changed_by=u.id "
        "WHERE h.complaint_id=%s ORDER BY h.created_at, h.id", (cid,)))


def responses(cid):
    return pd.DataFrame(fetch_all(
        "SELECT r.created_at AS time, u.name AS staff, r.message "
        "FROM responses r LEFT JOIN users u ON r.staff_id=u.id "
        "WHERE r.complaint_id=%s ORDER BY r.created_at, r.id", (cid,)))


def update_status(cid, new_status, by, note=""):
    row = fetch_one("SELECT status FROM complaints WHERE id=%s", (cid,))
    if not row:
        return False
    resolved_at = datetime.now() if new_status == "Resolved" else None
    execute("UPDATE complaints SET status=%s, resolved_at=%s WHERE id=%s", (new_status, resolved_at, cid))
    execute("INSERT INTO complaint_history (complaint_id,changed_by,old_status,new_status,note) "
            "VALUES (%s,%s,%s,%s,%s)", (cid, by, row["status"], new_status, note))
    return True


def assign(cid, department_id, staff_id, by):
    execute("UPDATE complaints SET department_id=%s, assigned_to=%s WHERE id=%s", (department_id, staff_id, cid))
    execute("INSERT INTO complaint_history (complaint_id,changed_by,old_status,new_status,note) "
            "SELECT id,%s,status,status,'Assigned / forwarded' FROM complaints WHERE id=%s", (by, cid))


def add_response(cid, staff_id, message):
    if not message.strip():
        return False
    execute("INSERT INTO responses (complaint_id,staff_id,message) VALUES (%s,%s,%s)",
            (cid, staff_id, message.strip()))
    return True


def set_category(cid, category, by):
    execute("UPDATE complaints SET category=%s WHERE id=%s", (category, cid))
    execute("INSERT INTO complaint_history (complaint_id,changed_by,old_status,new_status,note) "
            "SELECT id,%s,status,status,%s FROM complaints WHERE id=%s",
            (by, f"Category corrected to {category}", cid))
