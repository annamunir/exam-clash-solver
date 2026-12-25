"""Simulated user: mostly makes timetables, sometimes opens the home page."""
from locust import HttpUser, between, task


class ExamOfficer(HttpUser):
    wait_time = between(0.5, 1.5)

    @task(4)
    def make_timetable(self):
        self.client.post("/api/generate", json={"days": 5, "slots": 2, "attempts": 3000})

    @task(1)
    def open_home_page(self):
        self.client.get("/")
