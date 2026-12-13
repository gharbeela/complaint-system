"""Login, registration and user management (Administrator tasks)."""
import hashlib
import os
import re
from db import fetch_all, fetch_one, execute

STUDENT_ID_PATTERN = r"^\d{2}-\d{6}-\d{3}$"   # e.g. 01-136252-018
EMAIL_PATTERN = r"^[\w.+-]+@[\w-]+\.[\w.-]+$"


def hash_password(password, salt=None):
    salt = salt or os.urandom(8).hex()
    return salt + "$" + hashlib.sha256((salt + password).encode()).hexdigest()


def verify_password(password, stored):
    salt = stored.split("$")[0]
    return hash_password(password, salt) == stored


def login(login_id, password):
    user = fetch_one("SELECT * FROM users WHERE login_id=%s AND is_active=1", (login_id,))
    if user and verify_password(password, user["password_hash"]):
        return user
    return None


def validate_user(login_id, name, email, password, role):
    errors = []
    if not name.strip():
        errors.append("Name is required.")
    if not login_id.strip():
        errors.append("Login ID is required.")
    if role == "Student" and not re.match(STUDENT_ID_PATTERN, login_id.strip()):
        errors.append("Student ID must look like 01-136252-018.")
    if email and not re.match(EMAIL_PATTERN, email.strip()):
        errors.append("Email address is not valid.")
    if len(password) < 6:
        errors.append("Password must be at least 6 characters.")
    return errors


def add_user(login_id, name, email, password, role, department_id=None):
    errors = validate_user(login_id, name, email, password, role)
    if errors:
        return False, errors
    if fetch_one("SELECT id FROM users WHERE login_id=%s", (login_id.strip(),)):
        return False, ["This Login ID already exists."]
    execute(
        "INSERT INTO users (login_id,name,email,password_hash,role,department_id) VALUES (%s,%s,%s,%s,%s,%s)",
        (login_id.strip(), name.strip(), email.strip(), hash_password(password), role, department_id),
    )
    return True, ["User created."]


def list_users(role=None):
    sql = ("SELECT u.id, u.login_id, u.name, u.email, u.role, d.name AS department, u.is_active "
           "FROM users u LEFT JOIN departments d ON u.department_id=d.id")
    if role:
        return fetch_all(sql + " WHERE u.role=%s ORDER BY u.name", (role,))
    return fetch_all(sql + " ORDER BY u.role, u.name")


def update_user(user_id, name, email, role, department_id, is_active, new_password=""):
    execute("UPDATE users SET name=%s,email=%s,role=%s,department_id=%s,is_active=%s WHERE id=%s",
            (name, email, role, department_id, int(is_active), user_id))
    if new_password:
        execute("UPDATE users SET password_hash=%s WHERE id=%s", (hash_password(new_password), user_id))


def delete_user(user_id):
    execute("DELETE FROM users WHERE id=%s", (user_id,))


def staff_members():
    return fetch_all("SELECT id, name FROM users WHERE role IN ('Staff','Administrator') AND is_active=1 ORDER BY name")
