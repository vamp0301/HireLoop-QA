"""Direct database access for backend verification: assert what the API *stored*,
not just what it *returned*."""
import sqlite3


class DbHelper:
    def __init__(self, path: str):
        self.path = path

    def query(self, sql: str, params: tuple = ()) -> list[dict]:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            return [dict(r) for r in conn.execute(sql, params).fetchall()]
        finally:
            conn.close()

    def one(self, sql: str, params: tuple = ()) -> dict | None:
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def user_by_email(self, email: str) -> dict | None:
        return self.one("SELECT * FROM users WHERE email = ?", (email.lower(),))

    def applications_for(self, job_id: int, user_id: int) -> list[dict]:
        return self.query("SELECT * FROM applications WHERE job_id = ? AND user_id = ?", (job_id, user_id))
