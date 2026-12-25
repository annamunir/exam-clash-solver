"""Same user, but the number of users rises step by step."""
from locust import LoadTestShape

from locustfile import ExamOfficer  # noqa: F401


class GradualIncrease(LoadTestShape):
    steps = [(60, 1), (150, 4), (240, 8), (360, 15)]  # (until second, users)

    def tick(self):
        for until, users in self.steps:
            if self.get_run_time() < until:
                return users, 5
        return None
