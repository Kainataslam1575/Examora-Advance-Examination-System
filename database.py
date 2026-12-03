import sqlite3
import hashlib
import hmac
import secrets
import json
import os
from datetime import datetime

DB_PATH = os.getenv("EXAMORA_DB_PATH", "examora.db")


# ---------------- DATABASE CONNECTION ----------------

def connect():

    db = sqlite3.connect(
        DB_PATH,
        check_same_thread=False
    )

    db.row_factory = sqlite3.Row

    db.execute("PRAGMA foreign_keys = ON")

    return db


# ---------------- PASSWORD SECURITY ----------------

def hash_password(password):

    salt = secrets.token_bytes(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        310000
    )

    return salt.hex() + "$" + password_hash.hex()


def verify_password(password, stored_password):

    try:

        salt_hex, hash_hex = stored_password.split("$", 1)

        salt = bytes.fromhex(salt_hex)

        actual_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            310000
        )

        return hmac.compare_digest(
            actual_hash.hex(),
            hash_hex
        )

    except (ValueError, TypeError):
        return False


# ---------------- INITIALIZE DATABASE ----------------

def init_db():

    with connect() as db:

        db.executescript("""

        CREATE TABLE IF NOT EXISTS users (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            full_name TEXT NOT NULL,

            username TEXT NOT NULL UNIQUE COLLATE NOCASE,

            email TEXT NOT NULL UNIQUE COLLATE NOCASE,

            password_hash TEXT NOT NULL,

            role TEXT NOT NULL DEFAULT 'student',

            created_at TEXT NOT NULL

        );


        CREATE TABLE IF NOT EXISTS exams (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            title TEXT NOT NULL,

            subject TEXT NOT NULL,

            description TEXT,

            duration_minutes INTEGER NOT NULL,

            total_marks INTEGER NOT NULL,

            status TEXT NOT NULL DEFAULT 'draft',

            created_at TEXT NOT NULL

        );


        CREATE TABLE IF NOT EXISTS questions (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            exam_id INTEGER NOT NULL,

            question_type TEXT NOT NULL,

            question_text TEXT NOT NULL,

            options_json TEXT NOT NULL DEFAULT '[]',

            correct_answer TEXT NOT NULL,

            marks INTEGER NOT NULL,

            explanation TEXT,

            FOREIGN KEY(exam_id)
            REFERENCES exams(id)
            ON DELETE CASCADE

        );


        CREATE TABLE IF NOT EXISTS attempts (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            student_id INTEGER NOT NULL,

            exam_id INTEGER NOT NULL,

            score REAL NOT NULL,

            total_marks REAL NOT NULL,

            percentage REAL NOT NULL,

            answers_json TEXT NOT NULL,

            details_json TEXT NOT NULL,

            submitted_at TEXT NOT NULL,

            UNIQUE(student_id, exam_id),

            FOREIGN KEY(student_id)
            REFERENCES users(id),

            FOREIGN KEY(exam_id)
            REFERENCES exams(id)
            ON DELETE CASCADE

        );

        """)

        # Admin credentials are configured in Streamlit Secrets.

        try:

            import streamlit as st

            admin_username = st.secrets.get(
                "ADMIN_USERNAME",
                os.getenv("ADMIN_USERNAME", "admin")
            )

            admin_password = st.secrets.get(
                "ADMIN_PASSWORD",
                os.getenv("ADMIN_PASSWORD", "")
            )

        except Exception:

            admin_username = os.getenv(
                "ADMIN_USERNAME", "admin"
            )

            admin_password = os.getenv(
                "ADMIN_PASSWORD", ""
            )

        existing = db.execute(
            "SELECT id FROM users WHERE username=?",
            (admin_username,)
        ).fetchone()

        if admin_password and not existing:

            db.execute("""

                INSERT INTO users
                (full_name, username, email, password_hash,
                 role, created_at)

                VALUES (?, ?, ?, ?, ?, ?)

            """, (
                "System Administrator",
                admin_username,
                f"{admin_username}@examora.local",
                hash_password(admin_password),
                "admin",
                datetime.utcnow().isoformat()
            ))


# ---------------- USER REGISTRATION ----------------

def create_user(
    full_name,
    username,
    email,
    password,
    role="student"
):

    if role not in ["student", "admin"]:
        raise ValueError("Invalid user role.")

    with connect() as db:

        try:

            cursor = db.execute("""

                INSERT INTO users

                (full_name, username, email,
                 password_hash, role, created_at)

                VALUES (?, ?, ?, ?, ?, ?)

            """, (
                full_name,
                username,
                email,
                hash_password(password),
                role,
                datetime.utcnow().isoformat()
            ))

            return cursor.lastrowid

        except sqlite3.IntegrityError:

            raise ValueError(
                "Username or email already exists."
            )


# ---------------- USER AUTHENTICATION ----------------

def authenticate(username, password):

    with connect() as db:

        user = db.execute("""

            SELECT *
            FROM users
            WHERE username = ? COLLATE NOCASE

        """, (username,)).fetchone()

        if user:

            if verify_password(
                password,
                user["password_hash"]
            ):

                return dict(user)

    return None


# ---------------- STUDENT RECORDS ----------------

def list_students():

    with connect() as db:

        records = db.execute("""

            SELECT
                id,
                full_name,
                username,
                email,
                role,
                created_at

            FROM users

            ORDER BY id DESC

        """).fetchall()

        return [dict(row) for row in records]


# ---------------- CREATE EXAMINATION ----------------

def create_exam(
    title,
    subject,
    description,
    duration,
    total_marks,
    status
):

    with connect() as db:

        cursor = db.execute("""

            INSERT INTO exams

            (title, subject, description,
             duration_minutes, total_marks,
             status, created_at)

            VALUES (?, ?, ?, ?, ?, ?, ?)

        """, (
            title,
            subject,
            description,
            duration,
            total_marks,
            status,
            datetime.utcnow().isoformat()
        ))

        return cursor.lastrowid


# ---------------- GET EXAMINATIONS ----------------

def list_exams():

    with connect() as db:

        exams = db.execute("""

            SELECT *
            FROM exams
            ORDER BY id DESC

        """).fetchall()

        return [dict(row) for row in exams]


def get_exam(exam_id):

    with connect() as db:

        exam = db.execute("""

            SELECT *
            FROM exams
            WHERE id = ?

        """, (exam_id,)).fetchone()

        return dict(exam) if exam else None


def delete_exam(exam_id):

    with connect() as db:

        db.execute(
            "DELETE FROM exams WHERE id=?",
            (exam_id,)
        )


# ---------------- QUESTION BANK ----------------

def add_question(
    exam_id,
    question_type,
    question_text,
    choices,
    answer,
    marks,
    explanation
):

    with connect() as db:

        db.execute("""

            INSERT INTO questions

            (exam_id, question_type, question_text,
             options_json, correct_answer, marks,
             explanation)

            VALUES (?, ?, ?, ?, ?, ?, ?)

        """, (
            exam_id,
            question_type,
            question_text,
            json.dumps(choices),
            answer,
            marks,
            explanation
        ))


def get_questions(exam_id):

    with connect() as db:

        rows = db.execute("""

            SELECT *
            FROM questions
            WHERE exam_id = ?
            ORDER BY id

        """, (exam_id,)).fetchall()

        questions = []

        for row in rows:

            item = dict(row)

            item["options"] = json.loads(
                item.pop("options_json")
            )

            questions.append(item)

        return questions


# ---------------- EXAMINATION RESULTS ----------------

def save_attempt(
    student_id,
    exam_id,
    score,
    total_marks,
    answers,
    details
):

    percentage = (
        round(score / total_marks * 100, 2)
        if total_marks else 0
    )

    with connect() as db:

        db.execute("""

            INSERT OR IGNORE INTO attempts

            (student_id, exam_id, score,
             total_marks, percentage,
             answers_json, details_json,
             submitted_at)

            VALUES (?, ?, ?, ?, ?, ?, ?, ?)

        """, (
            student_id,
            exam_id,
            score,
            total_marks,
            percentage,
            json.dumps(answers),
            json.dumps(details),
            datetime.utcnow().isoformat()
        ))


def get_attempts(student_id=None):

    with connect() as db:

        query = """

            SELECT

                a.id,
                a.student_id,
                a.exam_id,
                a.score,
                a.total_marks,
                a.percentage,
                a.submitted_at,

                e.title AS exam_title,
                e.subject,

                u.full_name,
                u.username

            FROM attempts a

            JOIN exams e
            ON e.id = a.exam_id

            JOIN users u
            ON u.id = a.student_id

        """

        params = ()

        if student_id is not None:

            query += " WHERE a.student_id = ?"

            params = (student_id,)

        query += " ORDER BY a.submitted_at DESC"

        records = db.execute(
            query,
            params
        ).fetchall()

        return [dict(row) for row in records]


# ---------------- DASHBOARD STATISTICS ----------------

def count_records():

    with connect() as db:

        students = db.execute("""

            SELECT COUNT(*)
            FROM users
            WHERE role='student'

        """).fetchone()[0]

        exams = db.execute("""

            SELECT COUNT(*)
            FROM exams

        """).fetchone()[0]

        questions = db.execute("""

            SELECT COUNT(*)
            FROM questions

        """).fetchone()[0]

        attempts = db.execute("""

            SELECT COUNT(*)
            FROM attempts

        """).fetchone()[0]

        return {

            "students": students,

            "exams": exams,

            "questions": questions,

            "attempts": attempts

}
