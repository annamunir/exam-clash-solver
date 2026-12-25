"""Courses service: stores courses and the student groups that take them."""
import os
import re
import time

import psycopg
from flask import Flask, jsonify, request

from metrics import setup_metrics

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://exam:exam@localhost:5432/exam")

SAMPLE_COURSES = [
    ("CSC336", "Parallel and Distributed Computing", "BSE-7A, BSE-7B"),
    ("CSC392", "Mobile Application Development", "BSE-7A, BCS-7A"),
    ("CSC482", "Software Testing", "BSE-7B, BSE-6A"),
    ("CSC371", "Database Systems", "BCS-5A, BSE-4A"),
    ("CSC322", "Operating Systems", "BCS-5A, BSE-5A"),
    ("CSC339", "Computer Networks", "BCS-6A, BSE-5A"),
    ("CSC462", "Artificial Intelligence", "BCS-6A, BCS-7A"),
    ("CSC291", "Software Engineering Concepts", "BSE-4A, BCS-4A"),
    ("CSC211", "Data Structures", "BCS-3A, BSE-3A"),
    ("CSC241", "Object Oriented Programming", "BCS-2A, BSE-2A"),
    ("MTH105", "Multivariable Calculus", "BCS-3A, BSE-2A"),
    ("MTH262", "Statistics and Probability", "BCS-4A, BSE-3A, BSE-5A"),
    ("HUM102", "Report Writing Skills", "BCS-2A, BSE-3A"),
    ("MGT131", "Financial Accounting", "BSE-6A, BCS-6A"),
]


class DuplicateCourse(Exception):
    pass


class CourseStore:
    """All database access for this service lives here."""

    def connect(self):
        return psycopg.connect(DATABASE_URL, connect_timeout=3)

    def create_table(self):
        with self.connect() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS courses ("
                " code TEXT PRIMARY KEY, title TEXT NOT NULL, groups TEXT[] NOT NULL)"
            )

    def ping(self):
        with self.connect() as conn:
            conn.execute("SELECT 1")

    def all(self):
        with self.connect() as conn:
            rows = conn.execute("SELECT code, title, groups FROM courses ORDER BY code").fetchall()
        return [{"code": r[0], "title": r[1], "groups": r[2]} for r in rows]

    def add(self, course):
        try:
            with self.connect() as conn:
                conn.execute(
                    "INSERT INTO courses (code, title, groups) VALUES (%s, %s, %s)",
                    (course["code"], course["title"], course["groups"]),
                )
        except psycopg.errors.UniqueViolation as exc:
            raise DuplicateCourse(course["code"]) from exc

    def delete(self, code):
        with self.connect() as conn:
            return conn.execute("DELETE FROM courses WHERE code = %s", (code,)).rowcount > 0


def clean_course(data):
    """Validate user input. Returns (course, error); exactly one of them is None."""
    code = str(data.get("code", "")).strip().upper().replace(" ", "")
    title = str(data.get("title", "")).strip()
    groups = data.get("groups", "")
    if isinstance(groups, str):
        groups = groups.split(",")
    groups = sorted({str(g).strip().upper() for g in groups if str(g).strip()})
    if not re.fullmatch(r"[A-Z]{2,5}\d{2,4}", code):
        return None, "Course code must look like CSC336."
    if not title or len(title) > 100:
        return None, "Enter a course title of up to 100 characters."
    if not groups:
        return None, "Enter at least one student group, such as BSE-7A."
    return {"code": code, "title": title, "groups": groups}, None


def create_app(store=None):
    app = Flask(__name__)
    store = store or CourseStore()
    setup_metrics(app, "courses")

    @app.get("/health")
    def health():
        return jsonify(status="ok", service="courses")

    @app.get("/ready")
    def ready():
        try:
            store.ping()
            return jsonify(status="ready")
        except Exception:
            return jsonify(status="database unavailable"), 503

    @app.get("/courses")
    def list_courses():
        return jsonify(store.all())

    @app.post("/courses")
    def add_course():
        course, error = clean_course(request.get_json(silent=True) or {})
        if error:
            return jsonify(error=error), 400
        try:
            store.add(course)
        except DuplicateCourse:
            return jsonify(error=f"{course['code']} has already been added."), 409
        return jsonify(course), 201

    @app.delete("/courses/<code>")
    def delete_course(code):
        if store.delete(code.upper()):
            return "", 204
        return jsonify(error="Course not found."), 404

    @app.post("/courses/sample")
    def load_sample():
        added = 0
        for code, title, groups in SAMPLE_COURSES:
            course, _ = clean_course({"code": code, "title": title, "groups": groups})
            try:
                store.add(course)
                added += 1
            except DuplicateCourse:
                pass
        return jsonify(added=added)

    return app


def wait_for_database(store, tries=30):
    """The database pod may start after this one, so keep trying for a minute."""
    for attempt in range(tries):
        try:
            store.create_table()
            return
        except Exception as exc:
            print(f"Database not ready ({attempt + 1}/{tries}): {exc}", flush=True)
            time.sleep(2)
    raise SystemExit("Could not reach the database")
