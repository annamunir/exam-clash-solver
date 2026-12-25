import pytest

import app as web

COURSES = [{"code": "CSC336", "title": "Parallel Computing", "groups": ["BSE-7A"]}]
TIMETABLE = {
    "id": 1, "days": 2, "slots": 2, "attempts": 10, "seconds": 0.1, "solved_by": "pod-1",
    "clashes": 0, "same_day": 0, "created_at": "today",
    "exams": [{**COURSES[0], "day": 2, "slot": 1}],
}


@pytest.fixture
def client(monkeypatch):
    def fake_call(method, url, **kwargs):
        if url.endswith("/timetables/1"):
            return TIMETABLE
        if url.endswith("/timetables"):
            return TIMETABLE if method == "POST" else [TIMETABLE]
        if url.endswith("/sample"):
            return {"added": 14}
        return COURSES if method == "GET" else COURSES[0]

    monkeypatch.setattr(web, "call", fake_call)
    return web.create_app().test_client()


def test_health_and_version(client):
    assert client.get("/health").status_code == 200
    assert client.get("/version").get_json()["version"] == "dev"


def test_home_lists_courses(client):
    assert b"CSC336" in client.get("/").data


def test_grid_places_exam_in_right_cell():
    grid = web.make_grid(TIMETABLE)
    assert grid[1][0][0]["code"] == "CSC336"
    assert grid[0] == [[], []]


def test_generate_opens_the_timetable(client):
    response = client.post("/generate", data={"days": 2, "slots": 2, "attempts": 10})
    assert response.headers["Location"].endswith("/timetable/1")
    assert b"No clashes" in client.get("/timetable/1").data


def test_history_and_api(client):
    assert client.get("/history").status_code == 200
    assert client.post("/api/generate", json={}).status_code == 201


def test_friendly_page_when_a_service_is_down(monkeypatch):
    def broken(*args, **kwargs):
        raise web.ServiceError("One of the services is not responding.")

    monkeypatch.setattr(web, "call", broken)
    response = web.create_app().test_client().get("/")
    assert response.status_code == 503
    assert b"not responding" in response.data
