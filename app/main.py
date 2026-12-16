"""HireLoop: a small job portal API + UI, built as the system under test."""
import json
import os
import re
import sqlite3
import xml.etree.ElementTree as ET
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator, model_validator

from app import db, faults, search, security

@asynccontextmanager
async def lifespan(_app):
    db.init_db()
    yield


app = FastAPI(title="HireLoop", version="1.0.0", lifespan=lifespan)
STATIC = Path(__file__).parent / "static"
REPORTS = Path(__file__).parent.parent / "reports"
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$")


# ---------- schemas ----------

class RegisterIn(BaseModel):
    email: str
    password: str
    name: str = Field(min_length=1, max_length=80)
    role: Literal["seeker", "recruiter"]

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        if not EMAIL_RE.match(v):
            raise ValueError("invalid email")
        return v.lower()

    @field_validator("password")
    @classmethod
    def _password(cls, v: str) -> str:
        if len(v) < 8 and not faults.enabled("weak_password"):
            raise ValueError("password must be at least 8 characters")
        return v


class LoginIn(BaseModel):
    email: str
    password: str


class JobIn(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    company: str = Field(min_length=1, max_length=120)
    location: str = Field(min_length=1, max_length=60)
    min_exp: int = Field(ge=0, le=50)
    max_exp: int = Field(ge=0, le=50)
    salary_lpa: float | None = Field(default=None, gt=0)
    skills: list[str] = []
    description: str = ""

    @model_validator(mode="after")
    def _range(self):
        if self.max_exp < self.min_exp:
            raise ValueError("maximum experience can’t be less than minimum experience")
        return self


class StatusIn(BaseModel):
    status: Literal["shortlisted", "rejected"]


# ---------- helpers ----------

def job_out(row) -> dict:
    job = dict(row)
    job["skills"] = [s for s in job["skills"].split(",") if s]
    job["is_active"] = bool(job["is_active"])
    return job


def current_user(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "missing bearer token")
    user_id = security.read_token(authorization.removeprefix("Bearer "))
    if user_id is None:
        raise HTTPException(401, "invalid or expired token")
    with db.connect() as conn:
        row = conn.execute("SELECT id, email, name, role FROM users WHERE id = ?", (user_id,)).fetchone()
    if not row:
        raise HTTPException(401, "user not found")
    return dict(row)


def require_role(role: str):
    def checker(user: dict = Depends(current_user)) -> dict:
        if user["role"] != role:
            raise HTTPException(403, f"{role} role required")
        return user
    return checker


def get_job_or_404(conn, job_id: int):
    row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if not row:
        raise HTTPException(404, "job not found")
    return row


def get_own_job(conn, job_id: int, user: dict):
    job = get_job_or_404(conn, job_id)
    if job["recruiter_id"] != user["id"]:
        raise HTTPException(403, "not your job")
    return job


def latest_test_run() -> dict | None:
    """Summary of the last `make test` run, read from its JUnit report."""
    try:
        root = ET.parse(REPORTS / "junit.xml").getroot()
    except (OSError, ET.ParseError):
        return None
    suite = root if root.tag == "testsuite" else root.find("testsuite")
    a = suite.attrib
    total, failed = int(a["tests"]), int(a["failures"]) + int(a["errors"])
    skipped = int(a["skipped"])
    return {"total": total, "passed": total - failed - skipped, "failed": failed,
            "skipped": skipped, "seconds": round(float(a["time"]), 1),
            "finished_at": a.get("timestamp")}


def latest_fault_check() -> dict | None:
    """Result of the last `make faults` run."""
    try:
        return json.loads((REPORTS / "faults.json").read_text())
    except (OSError, ValueError):
        return None


# ---------- auth ----------

@app.post("/api/auth/register", status_code=201)
def register(body: RegisterIn):
    try:
        with db.connect() as conn:
            cur = conn.execute(
                "INSERT INTO users (email, password_hash, name, role) VALUES (?, ?, ?, ?)",
                (body.email, security.hash_password(body.password), body.name, body.role),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(409, "email already registered")
    return {"id": cur.lastrowid, "email": body.email, "name": body.name, "role": body.role}


@app.post("/api/auth/login")
def login(body: LoginIn):
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (body.email.lower(),)).fetchone()
    # Same message for unknown email and wrong password: no account enumeration.
    if not row or not security.verify_password(body.password, row["password_hash"]):
        raise HTTPException(401, "invalid email or password")
    return {"token": security.issue_token(row["id"]), "role": row["role"], "name": row["name"]}


@app.get("/api/me")
def me(user: dict = Depends(current_user)):
    return user


# ---------- jobs ----------

@app.get("/api/jobs")
def list_jobs(q: str = "", location: str | None = None,
              experience: int | None = Query(default=None, ge=0, le=50),
              page: int = Query(default=1, ge=1), size: int = Query(default=10, ge=1, le=50)):
    with db.connect() as conn:
        rows = [dict(r) for r in conn.execute("SELECT * FROM jobs").fetchall()]
    result = search.search(rows, q, location, experience, page, size)
    return {
        "items": [job_out(j) | {"score": j["score"]} for j in result.items],
        "page": result.page, "size": result.size,
        "total": result.total, "total_pages": result.total_pages,
    }


@app.post("/api/jobs", status_code=201)
def create_job(body: JobIn, user: dict = Depends(require_role("recruiter"))):
    skills = ",".join(s.strip() for s in body.skills if s.strip())
    with db.connect() as conn:
        cur = conn.execute(
            """INSERT INTO jobs (title, company, location, min_exp, max_exp, salary_lpa,
                                 skills, description, recruiter_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (body.title, body.company, body.location, body.min_exp, body.max_exp,
             body.salary_lpa, skills, body.description, user["id"]),
        )
        return job_out(get_job_or_404(conn, cur.lastrowid))


@app.get("/api/jobs/{job_id}")
def get_job(job_id: int):
    with db.connect() as conn:
        return job_out(get_job_or_404(conn, job_id))


@app.put("/api/jobs/{job_id}")
def update_job(job_id: int, body: JobIn, user: dict = Depends(require_role("recruiter"))):
    skills = ",".join(s.strip() for s in body.skills if s.strip())
    with db.connect() as conn:
        get_own_job(conn, job_id, user)
        conn.execute(
            """UPDATE jobs SET title = ?, company = ?, location = ?, min_exp = ?, max_exp = ?,
                              salary_lpa = ?, skills = ?, description = ? WHERE id = ?""",
            (body.title, body.company, body.location, body.min_exp, body.max_exp,
             body.salary_lpa, skills, body.description, job_id),
        )
        return job_out(get_job_or_404(conn, job_id))


@app.get("/api/me/jobs")
def my_jobs(user: dict = Depends(require_role("recruiter"))):
    """The recruiter's own postings, open and closed, with applicant counts by status."""
    with db.connect() as conn:
        rows = conn.execute(
            """SELECT j.*,
                      COUNT(a.id) AS applicants,
                      COALESCE(SUM(a.status = 'shortlisted'), 0) AS shortlisted
               FROM jobs j LEFT JOIN applications a ON a.job_id = j.id
               WHERE j.recruiter_id = ? GROUP BY j.id ORDER BY j.id DESC""", (user["id"],)
        ).fetchall()
    return [job_out(r) for r in rows]


@app.patch("/api/jobs/{job_id}/close")
def close_job(job_id: int, user: dict = Depends(require_role("recruiter"))):
    with db.connect() as conn:
        job = get_job_or_404(conn, job_id)
        if job["recruiter_id"] != user["id"] and not faults.enabled("idor_close_job"):
            raise HTTPException(403, "not your job")
        conn.execute("UPDATE jobs SET is_active = 0 WHERE id = ?", (job_id,))
        return job_out(get_job_or_404(conn, job_id))


# ---------- applications ----------

@app.post("/api/jobs/{job_id}/apply", status_code=201)
def apply(job_id: int, user: dict = Depends(require_role("seeker"))):
    with db.connect() as conn:
        job = get_job_or_404(conn, job_id)
        if not job["is_active"]:
            raise HTTPException(400, "job is closed")
        existing = conn.execute(
            "SELECT id FROM applications WHERE job_id = ? AND user_id = ?", (job_id, user["id"])
        ).fetchone()
        if existing and not faults.enabled("duplicate_apply"):
            raise HTTPException(409, "already applied")
        if existing:  # fault path: silently returns the same application as if new
            return {"id": existing["id"], "job_id": job_id, "status": "applied"}
        cur = conn.execute("INSERT INTO applications (job_id, user_id) VALUES (?, ?)", (job_id, user["id"]))
        return {"id": cur.lastrowid, "job_id": job_id, "status": "applied"}


@app.get("/api/me/applications")
def my_applications(user: dict = Depends(require_role("seeker"))):
    with db.connect() as conn:
        rows = conn.execute(
            """SELECT a.id, a.job_id, a.status, a.created_at, j.title, j.company, j.location,
                      j.is_active
               FROM applications a JOIN jobs j ON j.id = a.job_id
               WHERE a.user_id = ? ORDER BY a.id DESC""", (user["id"],)
        ).fetchall()
    return [dict(r) | {"is_active": bool(r["is_active"])} for r in rows]


@app.get("/api/jobs/{job_id}/applicants")
def applicants(job_id: int, user: dict = Depends(require_role("recruiter"))):
    with db.connect() as conn:
        get_own_job(conn, job_id, user)
        rows = conn.execute(
            """SELECT a.id, a.status, a.created_at, u.name, u.email FROM applications a
               JOIN users u ON u.id = a.user_id WHERE a.job_id = ? ORDER BY a.id""", (job_id,)
        ).fetchall()
    return [dict(r) for r in rows]


@app.patch("/api/applications/{app_id}")
def update_status(app_id: int, body: StatusIn, user: dict = Depends(require_role("recruiter"))):
    with db.connect() as conn:
        row = conn.execute(
            """SELECT a.id, j.recruiter_id FROM applications a JOIN jobs j ON j.id = a.job_id
               WHERE a.id = ?""", (app_id,)
        ).fetchone()
        if not row:
            raise HTTPException(404, "application not found")
        if row["recruiter_id"] != user["id"]:
            raise HTTPException(403, "not your job")
        conn.execute("UPDATE applications SET status = ? WHERE id = ?", (body.status, app_id))
    return {"id": app_id, "status": body.status}


# ---------- admin ----------

@app.get("/api/admin/stats")
def admin_stats(_user: dict = Depends(require_role("admin"))):
    with db.connect() as conn:
        def counts(sql: str) -> dict:
            return {k: n for k, n in conn.execute(sql).fetchall()}
        users = counts("SELECT role, COUNT(*) FROM users GROUP BY role")
        jobs = counts("SELECT CASE is_active WHEN 1 THEN 'open' ELSE 'closed' END, COUNT(*) "
                      "FROM jobs GROUP BY is_active")
        apps = counts("SELECT status, COUNT(*) FROM applications GROUP BY status")
    return {
        "users": {r: users.get(r, 0) for r in ("seeker", "recruiter", "admin")},
        "jobs": {k: jobs.get(k, 0) for k in ("open", "closed")},
        "applications": {s: apps.get(s, 0) for s in ("applied", "shortlisted", "rejected")},
        "test_run": latest_test_run(),
        "fault_check": latest_fault_check(),
    }


# ---------- test support & UI ----------

@app.post("/api/test/reset", include_in_schema=False)
def test_reset():
    if os.environ.get("HIRELOOP_ENV") != "test":
        raise HTTPException(404)
    db.reset_db()
    return {"ok": True}


@app.get("/health")
def health():
    return {"status": "ok"}


app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")
