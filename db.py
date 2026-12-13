"""Database layer. MySQL by default (local); SQLite when DB_BACKEND=sqlite (cloud demo)."""
import datetime
import os
import sqlite3
import mysql.connector

BACKEND = os.getenv("DB_BACKEND", "mysql").lower()
CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
}
DB_NAME = os.getenv("DB_NAME", "complaint_system")
HERE = os.path.dirname(os.path.abspath(__file__))
SQLITE_PATH = os.getenv("SQLITE_PATH", os.path.join(HERE, "complaints.db"))


def _conv(v):
    if isinstance(v, datetime.datetime):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, datetime.date):
        return v.isoformat()
    return v


def _sqlite_conn():
    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def get_conn(use_db=True):
    cfg = dict(CONFIG)
    if use_db:
        cfg["database"] = DB_NAME
    return mysql.connector.connect(**cfg)


def fetch_all(sql, params=()):
    if BACKEND == "sqlite":
        conn = _sqlite_conn()
        try:
            rows = conn.execute(sql.replace("%s", "?"), tuple(_conv(p) for p in params)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()


def fetch_one(sql, params=()):
    rows = fetch_all(sql, params)
    return rows[0] if rows else None


def execute(sql, params=()):
    """Run INSERT/UPDATE/DELETE. Returns the last inserted id."""
    if BACKEND == "sqlite":
        conn = _sqlite_conn()
        try:
            cur = conn.execute(sql.replace("%s", "?"), tuple(_conv(p) for p in params))
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    finally:
        cur.close()
        conn.close()


def init_db():
    """Create the database/tables from the schema file."""
    if BACKEND == "sqlite":
        conn = _sqlite_conn()
        with open(os.path.join(HERE, "schema_sqlite.sql"), encoding="utf-8") as f:
            conn.executescript(f.read())
        conn.close()
        return
    conn = get_conn(use_db=False)
    cur = conn.cursor()
    cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
    conn.commit()
    cur.close()
    conn.close()
    with open(os.path.join(HERE, "schema.sql"), encoding="utf-8") as f:
        statements = [s.strip() for s in f.read().split(";") if s.strip()]
    conn = get_conn()
    cur = conn.cursor()
    for s in statements:
        cur.execute(s)
    conn.commit()
    cur.close()
    conn.close()
