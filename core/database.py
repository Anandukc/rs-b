"""
Database connection pool and helper functions using PyMySQL.
"""
import pymysql
from pymysql.cursors import DictCursor
from contextlib import contextmanager
import config


# ─── Connection pool (simple pool via repeated connections) ──────────────────
_pool = None


def init_db():
    """Verify DB connection at startup."""
    conn = _get_connection()
    conn.close()
    print("[Database] Connection verified successfully.")


def _get_connection():
    """Create a new database connection."""
    return pymysql.connect(
        host=config.DB_HOST,
        port=config.DB_PORT,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME,
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=True,
    )


@contextmanager
def get_db():
    """Context manager that yields a DB connection and closes it after use."""
    conn = _get_connection()
    try:
        yield conn
    finally:
        conn.close()


# ─── User helpers ────────────────────────────────────────────────────────────

def create_user(username: str, email: str, hashed_password: str) -> int:
    """Insert a new user and return the user ID."""
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
                (username, email, hashed_password),
            )
            return cur.lastrowid


def get_user_by_email(email: str) -> dict | None:
    """Fetch user by email."""
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE email = %s", (email,))
            return cur.fetchone()


def get_user_by_id(user_id: int) -> dict | None:
    """Fetch user by ID."""
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE id = %s", (user_id,))
            return cur.fetchone()


# ─── Job helpers ─────────────────────────────────────────────────────────────

def create_job(user_id: int, title: str, description: str,
               required_skills: str, min_experience: int, education: str) -> int:
    """Insert a new job posting and return the job ID."""
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO jobs (user_id, title, description, required_skills,
                   min_experience, education) VALUES (%s, %s, %s, %s, %s, %s)""",
                (user_id, title, description, required_skills, min_experience, education),
            )
            return cur.lastrowid


def get_jobs_by_user(user_id: int) -> list[dict]:
    """Fetch all jobs for a user, newest first."""
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM jobs WHERE user_id = %s ORDER BY created_at DESC",
                (user_id,),
            )
            return cur.fetchall()


def get_job_by_id(job_id: int) -> dict | None:
    """Fetch a single job."""
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM jobs WHERE id = %s", (job_id,))
            return cur.fetchone()


# ─── Resume helpers ──────────────────────────────────────────────────────────

def create_resume(job_id: int, original_name: str, stored_name: str,
                  file_path: str, file_type: str) -> int:
    """Insert a resume record."""
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO resumes (job_id, original_name, stored_name,
                   file_path, file_type) VALUES (%s, %s, %s, %s, %s)""",
                (job_id, original_name, stored_name, file_path, file_type),
            )
            return cur.lastrowid


# ─── Candidate helpers ──────────────────────────────────────────────────────

def create_candidate(resume_id: int, job_id: int, name: str, email: str,
                     phone: str, experience_years: int, education: str,
                     skills: str, organizations: str, raw_text: str,
                     parsed_ok: bool = True) -> int:
    """Insert a candidate record."""
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO candidates (resume_id, job_id, name, email, phone,
                   experience_years, education, skills, organizations, raw_text,
                   parsed_ok) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (resume_id, job_id, name, email, phone, experience_years,
                 education, skills, organizations, raw_text, int(parsed_ok)),
            )
            return cur.lastrowid


def get_candidate_by_id(candidate_id: int) -> dict | None:
    """Fetch a candidate with resume and score info."""
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT c.*, r.original_name, r.file_type,
                          s.skill_score, s.semantic_score, s.rule_score,
                          s.total_score, s.status
                   FROM candidates c
                   JOIN resumes r ON c.resume_id = r.id
                   LEFT JOIN scores s ON s.candidate_id = c.id
                   WHERE c.id = %s""",
                (candidate_id,),
            )
            return cur.fetchone()


# ─── Score helpers ───────────────────────────────────────────────────────────

def create_score(candidate_id: int, job_id: int, skill_score: float,
                 semantic_score: float, rule_score: float,
                 total_score: float, status: str) -> int:
    """Insert a score record."""
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO scores (candidate_id, job_id, skill_score,
                   semantic_score, rule_score, total_score, status)
                   VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                (candidate_id, job_id, skill_score, semantic_score,
                 rule_score, total_score, status),
            )
            return cur.lastrowid


def delete_candidate(candidate_id: int) -> dict | None:
    """Delete a candidate, their score, resume record, and uploaded file."""
    with get_db() as conn:
        with conn.cursor() as cur:
            # Fetch resume info before deleting
            cur.execute(
                "SELECT r.id as resume_id, r.file_path FROM candidates c "
                "JOIN resumes r ON c.resume_id = r.id WHERE c.id = %s",
                (candidate_id,),
            )
            resume = cur.fetchone()
            # Delete candidate (scores cascade automatically)
            cur.execute("DELETE FROM candidates WHERE id = %s", (candidate_id,))
            if resume:
                cur.execute("DELETE FROM resumes WHERE id = %s", (resume["resume_id"],))
            return resume


def get_results_by_job(job_id: int, status_filter: str = None) -> list[dict]:
    """Fetch ranked candidates for a job, with optional status filter."""
    with get_db() as conn:
        with conn.cursor() as cur:
            query = """
                SELECT c.id as candidate_id, c.name, c.email, c.phone,
                       c.skills, c.experience_years, c.education,
                       r.original_name, r.file_type,
                       s.skill_score, s.semantic_score, s.rule_score,
                       s.total_score, s.status
                FROM candidates c
                JOIN resumes r ON c.resume_id = r.id
                JOIN scores s ON s.candidate_id = c.id
                WHERE c.job_id = %s
            """
            params = [job_id]
            if status_filter and status_filter != "all":
                query += " AND s.status = %s"
                params.append(status_filter)
            query += " ORDER BY s.total_score DESC"
            cur.execute(query, params)
            return cur.fetchall()


def get_job_stats(user_id: int) -> dict:
    """Get dashboard statistics for a user."""
    with get_db() as conn:
        with conn.cursor() as cur:
            # Total jobs
            cur.execute("SELECT COUNT(*) as cnt FROM jobs WHERE user_id = %s", (user_id,))
            total_jobs = cur.fetchone()["cnt"]

            # Total candidates across user's jobs
            cur.execute(
                """SELECT COUNT(*) as cnt FROM candidates c
                   JOIN jobs j ON c.job_id = j.id WHERE j.user_id = %s""",
                (user_id,),
            )
            total_candidates = cur.fetchone()["cnt"]

            # Shortlisted
            cur.execute(
                """SELECT COUNT(*) as cnt FROM scores s
                   JOIN jobs j ON s.job_id = j.id
                   WHERE j.user_id = %s AND s.status = 'shortlisted'""",
                (user_id,),
            )
            shortlisted = cur.fetchone()["cnt"]

            # Rejected
            cur.execute(
                """SELECT COUNT(*) as cnt FROM scores s
                   JOIN jobs j ON s.job_id = j.id
                   WHERE j.user_id = %s AND s.status = 'rejected'""",
                (user_id,),
            )
            rejected = cur.fetchone()["cnt"]

            return {
                "total_jobs": total_jobs,
                "total_candidates": total_candidates,
                "shortlisted": shortlisted,
                "rejected": rejected,
            }


def get_candidate_count_by_job(job_id: int) -> int:
    """Get total candidate count for a specific job."""
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) as cnt FROM candidates WHERE job_id = %s", (job_id,))
            return cur.fetchone()["cnt"]
