"""Web service: the pages users see. It has no database access of its own;
it asks the Courses and Scheduler services for everything."""
import os
import socket

import requests
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for

from metrics import setup_metrics

COURSES_URL = os.getenv("COURSES_URL", "http://localhost:5001")
SCHEDULER_URL = os.getenv("SCHEDULER_URL", "http://localhost:5002")
APP_VERSION = os.getenv("APP_VERSION", "dev")


class ServiceError(Exception):
    def __init__(self, message, status=503):
        super().__init__(message)
        self.status = status


def call(method, url, **kwargs):
    """Call another microservice and turn any failure into a readable message."""
    try:
        response = requests.request(method, url, timeout=60, **kwargs)
    except requests.RequestException:
        raise ServiceError("One of the services is not responding. Try again shortly.") from None
    if response.status_code >= 400:
        try:
            message = response.json()["error"]
        except (ValueError, KeyError, TypeError):
            message = "One of the services returned an error."
        raise ServiceError(message, response.status_code)
    return response.json() if response.content else None


def make_grid(timetable):
    """Arrange exams as rows of days and columns of slots for the page."""
    grid = [[[] for _ in range(timetable["slots"])] for _ in range(timetable["days"])]
    for exam in timetable["exams"]:
        grid[exam["day"] - 1][exam["slot"] - 1].append(exam)
    return grid


def create_app():
    app = Flask(__name__)
    # Only used to sign short messages such as "Course added"; there are no logins.
    app.secret_key = os.getenv("FLASH_KEY", "exam-clash-solver")
    setup_metrics(app, "web")

    @app.context_processor
    def footer():
        return {"version": APP_VERSION, "pod": socket.gethostname()}

    @app.errorhandler(ServiceError)
    def service_error(exc):
        if request.path.startswith("/api/"):
            return jsonify(error=str(exc)), exc.status
        return render_template("error.html", message=str(exc)), exc.status

    @app.get("/health")
    def health():
        return jsonify(status="ok", service="web")

    @app.get("/version")
    def version():
        return jsonify(version=APP_VERSION, pod=socket.gethostname())

    @app.get("/")
    def home():
        return render_template("home.html", courses=call("GET", f"{COURSES_URL}/courses"))

    @app.post("/courses")
    def add_course():
        data = {k: request.form.get(k, "") for k in ("code", "title", "groups")}
        try:
            course = call("POST", f"{COURSES_URL}/courses", json=data)
            flash(f"{course['code']} added.", "good")
        except ServiceError as exc:
            flash(str(exc), "bad")
        return redirect(url_for("home"))

    @app.post("/courses/<code>/delete")
    def delete_course(code):
        try:
            call("DELETE", f"{COURSES_URL}/courses/{code}")
            flash(f"{code} removed.", "good")
        except ServiceError as exc:
            flash(str(exc), "bad")
        return redirect(url_for("home"))

    @app.post("/sample")
    def sample():
        added = call("POST", f"{COURSES_URL}/courses/sample")["added"]
        flash(f"{added} sample courses added.", "good")
        return redirect(url_for("home"))

    @app.post("/generate")
    def generate():
        data = {k: request.form.get(k) for k in ("days", "slots", "attempts")}
        try:
            result = call("POST", f"{SCHEDULER_URL}/timetables", json=data)
        except ServiceError as exc:
            flash(str(exc), "bad")
            return redirect(url_for("home"))
        return redirect(url_for("timetable", timetable_id=result["id"]))

    @app.get("/timetable/<int:timetable_id>")
    def timetable(timetable_id):
        result = call("GET", f"{SCHEDULER_URL}/timetables/{timetable_id}")
        return render_template("timetable.html", t=result, grid=make_grid(result))

    @app.get("/history")
    def history():
        return render_template("history.html", items=call("GET", f"{SCHEDULER_URL}/timetables"))

    # JSON versions used by the load test
    @app.post("/api/sample")
    def api_sample():
        return jsonify(call("POST", f"{COURSES_URL}/courses/sample"))

    @app.post("/api/generate")
    def api_generate():
        data = request.get_json(silent=True) or {}
        return jsonify(call("POST", f"{SCHEDULER_URL}/timetables", json=data)), 201

    return app


app = create_app()
