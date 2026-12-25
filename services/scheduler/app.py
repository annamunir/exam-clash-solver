"""Scheduler service: gets courses from the Courses service and builds a timetable."""
import os
import socket
import threading
import time

import psycopg
import requests
from flask import Flask, jsonify, request
from prometheus_client import Counter
from psycopg.types.json import Jsonb

from metrics import setup_metrics
from solver import solve

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://exam:exam@localhost:5432/exam")
COURSES_URL = os.getenv("COURSES_URL", "http://localhost:5001")

ATTEMPTS = Counter("solver_attempts_total", "Candidate timetables tried by the solver")

# Only two heavy calculations at a time, so health checks still get a quick answer.
solver_slots = threading.BoundedSemaphore(2)


class TimetableStore:
    def connect(self):
        return psycopg.connect(DATABASE_URL, connect_timeout=3)

    def create_table(self):
        with self.connect() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS timetables ("
                " id BIGSERIAL PRIMARY KEY, created_at TIMESTAMPTZ NOT NULL DEFAULT now(),"
                " result JSONB NOT NULL)"
            )

    def ping(self):
        with self.connect() as conn:
            conn.execute("SELECT 1")

    def save(self, result):
        with self.connect() as conn:
            return conn.execute(
                "INSERT INTO timetables (result) VALUES (%s) RETURNING id", (Jsonb(result),)
            ).fetchone()[0]

    def get(self, timetable_id):
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id, created_at, result FROM timetables WHERE id = %s", (timetable_id,)
            ).fetchone()
        return self._format(row) if row else None

    def recent(self):
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, created_at, result FROM timetables ORDER BY id DESC LIMIT 10"
            ).fetchall()
        return [self._format(r) for r in rows]

    @staticmethod
    def _format(row):
        return {"id": row[0], "created_at": row[1].strftime("%d %b %Y, %H:%M UTC"), **row[2]}


def fetch_courses():
    response = requests.get(f"{COURSES_URL}/courses", timeout=20)
    response.raise_for_status()
    return response.json()


def read_number(data, name, default, low, high):
    try:
        value = int(data.get(name, default))
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a whole number") from None
    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return value


def create_app(store=None, get_courses=fetch_courses):
    app = Flask(__name__)
    store = store or TimetableStore()
    setup_metrics(app, "scheduler")

    @app.get("/health")
    def health():
        return jsonify(status="ok", service="scheduler")

    @app.get("/ready")
    def ready():
        try:
            store.ping()
            return jsonify(status="ready")
        except Exception:
            return jsonify(status="database unavailable"), 503

    @app.post("/timetables")
    def create_timetable():
        data = request.get_json(silent=True) or {}
        try:
            days = read_number(data, "days", 5, 1, 14)
            slots = read_number(data, "slots", 2, 1, 4)
            attempts = read_number(data, "attempts", 1000, 1, 5000)
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        try:
            courses = get_courses()
        except requests.RequestException:
            return jsonify(error="The Courses service is not responding."), 503
        if not courses:
            return jsonify(error="Add some courses first."), 400

        with solver_slots:
            started = time.perf_counter()
            result = solve(courses, days, slots, attempts)
            seconds = time.perf_counter() - started
        ATTEMPTS.inc(attempts)
        result.update(
            days=days, slots=slots, attempts=attempts,
            seconds=round(seconds, 2), solved_by=socket.gethostname(),
        )
        result["id"] = store.save(result)
        return jsonify(result), 201

    @app.get("/timetables")
    def recent():
        return jsonify(store.recent())

    @app.get("/timetables/<int:timetable_id>")
    def get_timetable(timetable_id):
        result = store.get(timetable_id)
        if result is None:
            return jsonify(error="Timetable not found."), 404
        return jsonify(result)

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
