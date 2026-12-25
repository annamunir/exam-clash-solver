import pytest
import requests

from app import create_app
from solver import find_conflicts, solve

COURSES = [
    {"code": "AAA100", "title": "A", "groups": ["G1", "G2"]},
    {"code": "BBB100", "title": "B", "groups": ["G2", "G3"]},
    {"code": "CCC100", "title": "C", "groups": ["G3", "G1"]},
    {"code": "DDD100", "title": "D", "groups": ["G4"]},
]


class FakeStore:
    def __init__(self):
        self.rows = []

    def ping(self):
        pass

    def save(self, result):
        self.rows.append(result)
        return len(self.rows)

    def get(self, number):
        return self.rows[number - 1] if 0 < number <= len(self.rows) else None

    def recent(self):
        return self.rows


def make_client(get_courses=lambda: COURSES):
    return create_app(FakeStore(), get_courses).test_client()


def test_conflicts_come_from_shared_groups():
    assert find_conflicts(COURSES) == [[1, 2], [0, 2], [0, 1], []]


def test_no_group_sits_two_papers_at_once():
    result = solve(COURSES, days=3, slots_per_day=1, attempts=50, seed=1)
    seen = set()
    for exam in result["exams"]:
        for group in exam["groups"]:
            key = (exam["day"], exam["slot"], group)
            assert key not in seen
            seen.add(key)
    assert result["clashes"] == 0
    assert len(result["exams"]) == len(COURSES)


def test_impossible_timetable_reports_clashes():
    # Three courses that all clash cannot fit in two slots
    assert solve(COURSES, days=1, slots_per_day=2, attempts=50, seed=1)["clashes"] == 1


def test_papers_are_spread_over_days_when_possible():
    assert solve(COURSES, days=3, slots_per_day=2, attempts=50, seed=1)["same_day"] == 0


def test_create_and_read_timetable():
    client = make_client()
    created = client.post("/timetables", json={"days": 3, "slots": 2, "attempts": 20})
    assert created.status_code == 201
    assert client.get(f"/timetables/{created.get_json()['id']}").status_code == 200
    assert client.get("/timetables/99").status_code == 404


@pytest.mark.parametrize("bad", [{"days": 0}, {"slots": 9}, {"attempts": "many"}])
def test_bad_settings_are_rejected(bad):
    assert make_client().post("/timetables", json=bad).status_code == 400


def test_no_courses_is_reported():
    assert make_client(lambda: []).post("/timetables", json={}).status_code == 400


def test_courses_service_down_is_handled():
    def broken():
        raise requests.ConnectionError()

    assert make_client(broken).post("/timetables", json={}).status_code == 503
