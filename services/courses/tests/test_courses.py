import os

import pytest

from app import SAMPLE_COURSES, DuplicateCourse, clean_course, create_app


class FakeStore:
    """Keeps courses in memory so unit tests do not need a real database."""

    def __init__(self):
        self.rows = {}

    def ping(self):
        pass

    def all(self):
        return [self.rows[k] for k in sorted(self.rows)]

    def add(self, course):
        if course["code"] in self.rows:
            raise DuplicateCourse(course["code"])
        self.rows[course["code"]] = course

    def delete(self, code):
        return self.rows.pop(code, None) is not None


@pytest.fixture
def client():
    return create_app(FakeStore()).test_client()


GOOD = {"code": "csc 336", "title": "Parallel Computing", "groups": "bse-7a, BSE-7B, bse-7a"}


def test_health(client):
    assert client.get("/health").get_json()["service"] == "courses"


def test_input_is_cleaned():
    course, error = clean_course(GOOD)
    assert error is None
    assert course["code"] == "CSC336"
    assert course["groups"] == ["BSE-7A", "BSE-7B"]


@pytest.mark.parametrize("change", [{"code": "336"}, {"title": " "}, {"groups": " , "}])
def test_bad_input_is_rejected(client, change):
    assert client.post("/courses", json={**GOOD, **change}).status_code == 400


def test_add_list_and_delete(client):
    assert client.post("/courses", json=GOOD).status_code == 201
    assert [c["code"] for c in client.get("/courses").get_json()] == ["CSC336"]
    assert client.delete("/courses/CSC336").status_code == 204
    assert client.get("/courses").get_json() == []


def test_duplicate_is_rejected(client):
    client.post("/courses", json=GOOD)
    assert client.post("/courses", json=GOOD).status_code == 409


def test_sample_can_be_loaded_twice(client):
    assert client.post("/courses/sample").get_json()["added"] == len(SAMPLE_COURSES)
    assert client.post("/courses/sample").get_json()["added"] == 0


def test_metrics_are_exposed(client):
    client.get("/courses")
    assert b"http_requests_total" in client.get("/metrics").data


@pytest.mark.skipif(os.getenv("DEMO_FAIL") != "1", reason="only used to demonstrate a failing pipeline")
def test_deliberate_failure_for_demo():
    assert False, "Deliberate failure: the pipeline must stop here"
