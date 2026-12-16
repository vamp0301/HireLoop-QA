"""SQLite persistence for HireLoop (the system under test)."""
import os
import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    name          TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('seeker', 'recruiter')),
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS jobs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    title        TEXT NOT NULL,
    company      TEXT NOT NULL,
    location     TEXT NOT NULL,
    min_exp      INTEGER NOT NULL CHECK (min_exp >= 0),
    max_exp      INTEGER NOT NULL,
    salary_lpa   REAL,
    skills       TEXT NOT NULL DEFAULT '',
    description  TEXT NOT NULL DEFAULT '',
    recruiter_id INTEGER NOT NULL REFERENCES users(id),
    is_active    INTEGER NOT NULL DEFAULT 1,
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    CHECK (max_exp >= min_exp)
);
CREATE TABLE IF NOT EXISTS applications (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id     INTEGER NOT NULL REFERENCES jobs(id),
    user_id    INTEGER NOT NULL REFERENCES users(id),
    status     TEXT NOT NULL DEFAULT 'applied'
               CHECK (status IN ('applied', 'shortlisted', 'rejected')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (job_id, user_id)
);
"""


def db_path() -> str:
    return os.environ.get("HIRELOOP_DB", "hireloop.db")


@contextmanager
def connect():
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


def reset_db() -> None:
    with connect() as conn:
        conn.executescript(
            "DELETE FROM applications; DELETE FROM jobs; DELETE FROM users;"
            "DELETE FROM sqlite_sequence;"
        )
