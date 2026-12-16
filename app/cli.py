"""Command-line admin for HireLoop.

    python -m app.cli seed                                   # fictional demo data
    python -m app.cli create-admin EMAIL NAME [--password P] # admins exist only via this command
"""
import argparse
import getpass
import sqlite3

from app import db, security

DEMO_PASSWORD = "Demo@12345"

# Every company here is fictional; "(sample)" keeps that visible in the UI.
SAMPLE_JOBS = [
    ("SDET II", "Northwind Labs (sample)", "Pune", 2, 5, 18,
     "python,playwright,api testing,ci",
     "Own the end-to-end test suite for a payments dashboard and keep the pipeline under ten minutes."),
    ("QA Engineer", "Fabrikam Health (sample)", "Pune", 0, 2, 9,
     "manual testing,sql,postman",
     "Write and run test cases for a patient-booking app and file clear, reproducible bug reports."),
    ("Senior Automation Engineer", "Contoso Retail (sample)", "Bengaluru", 5, 9, 32,
     "java,selenium,testng,jenkins",
     "Lead a team of four moving a legacy Selenium suite to a stable, parallel framework."),
    ("Backend Developer", "Tailspin Travel (sample)", "Bengaluru", 1, 4, 16,
     "python,fastapi,postgresql,docker",
     "Build booking APIs and the tests that keep them honest."),
    ("Performance Test Engineer", "Litware Media (sample)", "Hyderabad", 3, 6, 21,
     "k6,jmeter,grafana,python",
     "Load-test streaming services before every major release and report capacity limits."),
    ("Frontend Engineer", "Adventure Works (sample)", "Remote", 2, 6, 24,
     "typescript,react,playwright,accessibility",
     "Ship accessible product screens with component and end-to-end tests."),
    ("Mobile QA Analyst", "Wingtip Games (sample)", "Noida", 1, 3, 11,
     "appium,android,ios,charles proxy",
     "Test mobile game releases across devices and track crash regressions."),
    ("Data QA Engineer", "Proseware Analytics (sample)", "Gurugram", 2, 5, 17,
     "sql,python,great expectations,airflow",
     "Validate data pipelines and catch bad rows before they reach dashboards."),
]

SAMPLE_USERS = [
    ("recruiter@hireloop.test", "Priya Raman (sample)", "recruiter"),
    ("recruiter2@hireloop.test", "Arjun Mehta (sample)", "recruiter"),
    ("seeker@hireloop.test", "Asha Verma (sample)", "seeker"),
    ("seeker2@hireloop.test", "Rohan Gupta (sample)", "seeker"),
]


def _user(conn, email: str, name: str, role: str, password: str) -> int:
    row = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if row:
        return row["id"]
    return conn.execute(
        "INSERT INTO users (email, password_hash, name, role) VALUES (?, ?, ?, ?)",
        (email, security.hash_password(password), name, role),
    ).lastrowid


def seed() -> None:
    db.init_db()
    with db.connect() as conn:
        ids = {email: _user(conn, email, name, role, DEMO_PASSWORD) for email, name, role in SAMPLE_USERS}
        if conn.execute("SELECT 1 FROM jobs WHERE company LIKE '%(sample)'").fetchone():
            print("Sample jobs already present; users checked.")
        else:
            recruiters = [ids["recruiter@hireloop.test"], ids["recruiter2@hireloop.test"]]
            job_ids = [
                conn.execute(
                    """INSERT INTO jobs (title, company, location, min_exp, max_exp, salary_lpa,
                                         skills, description, recruiter_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (*job, recruiters[i % 2]),
                ).lastrowid
                for i, job in enumerate(SAMPLE_JOBS)
            ]
            seekers = [ids["seeker@hireloop.test"], ids["seeker2@hireloop.test"]]
            for job_id, user_id, status in [(job_ids[0], seekers[0], "shortlisted"),
                                            (job_ids[2], seekers[0], "applied"),
                                            (job_ids[1], seekers[0], "rejected"),
                                            (job_ids[0], seekers[1], "applied")]:
                conn.execute("INSERT INTO applications (job_id, user_id, status) VALUES (?, ?, ?)",
                             (job_id, user_id, status))
            print(f"Added {len(SAMPLE_JOBS)} sample jobs and 4 applications.")
    print(f"Sample accounts (password {DEMO_PASSWORD}):")
    for email, name, role in SAMPLE_USERS:
        print(f"  {role:<10} {email}")


def create_admin(email: str, name: str, password: str | None) -> None:
    password = password or getpass.getpass("Password (8+ characters): ")
    if len(password) < 8:
        raise SystemExit("password must be at least 8 characters")
    db.init_db()
    try:
        with db.connect() as conn:
            conn.execute(
                "INSERT INTO users (email, password_hash, name, role) VALUES (?, ?, ?, 'admin')",
                (email.lower(), security.hash_password(password), name),
            )
    except sqlite3.IntegrityError:
        raise SystemExit(f"{email} is already registered")
    print(f"Admin {email} created.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("seed", help="add fictional sample users, jobs and applications")
    admin = sub.add_parser("create-admin", help="create an admin account")
    admin.add_argument("email")
    admin.add_argument("name")
    admin.add_argument("--password")
    args = parser.parse_args()
    if args.command == "seed":
        seed()
    else:
        create_admin(args.email, args.name, args.password)


if __name__ == "__main__":
    main()
