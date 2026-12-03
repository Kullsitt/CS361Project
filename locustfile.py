import os
import random

from locust import HttpUser, between, task

LOADTEST_USER = "test1@tu.ac.th"
LOADTEST_PASSWORD = "123456"


class WebsiteUser(HttpUser):
    host = os.getenv("LOADTEST_HOST", "http://127.0.0.1:8000")
    wait_time = between(1, 3)

    def on_start(self):
        response = self.client.post(
            "/api/login",
            json={"email": LOADTEST_USER, "password": LOADTEST_PASSWORD},
            name="login",
        )
        if response.status_code != 200:
            raise RuntimeError(f"Login failed: {response.status_code}")

        login_data = response.json()
        token = login_data["access_token"]
        self.user_id = str(login_data["user"]["id"])
        self.headers = {"Authorization": f"Bearer {token}"}

        response = self.client.get("/api/professors", name="load test IDs")
        if response.status_code != 200:
            raise RuntimeError(f"Could not load test IDs: {response.status_code}")

        self.test_ids = [
            professor["id"]
            for professor in response.json().get("data", [])
            if professor.get("id")
            and "frws-loadtest-" in (professor.get("email") or "").lower()
        ]
        if not self.test_ids:
            self.test_ids = [self.user_id]

    @task(4)
    def list_page(self):
        self.client.get("/api/professors", name="list page")

    @task(4)
    def detail_page(self):
        professor_id = random.choice(self.test_ids)
        self.client.get(
            f"/api/professors/{professor_id}",
            name="detail page",
        )

    @task(2)
    def save(self):
        phone_number = f"LOADTEST-{random.randint(100000, 999999)}"
        self.client.put(
            "/api/profile/me",
            headers=self.headers,
            json={"phone_number": phone_number},
            name="save",
        )
