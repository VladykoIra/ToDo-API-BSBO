import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


class TestToDoAPI(unittest.TestCase):
    def test_root(self):
        response = client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["contact"]["name"], "Латыпов Владислав Витальевич")

    def test_all_tasks(self):
        data = client.get("/tasks").json()
        self.assertEqual(data["count"], 4)
        self.assertEqual(len(data["tasks"]), 4)

    def test_quadrant(self):
        response = client.get("/tasks/quadrant/Q1")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)

    def test_invalid_quadrant(self):
        self.assertEqual(client.get("/tasks/quadrant/Q5").status_code, 400)

    def test_task_by_id(self):
        self.assertEqual(client.get("/tasks/1").json()["id"], 1)

    def test_task_not_found(self):
        self.assertEqual(client.get("/tasks/999").status_code, 404)

    def test_stats(self):
        response = client.get("/tasks/stats")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["total_tasks"], 4)
        self.assertEqual(data["by_quadrant"], {"Q1": 1, "Q2": 1, "Q3": 1, "Q4": 1})
        self.assertEqual(data["by_status"], {"completed": 1, "pending": 3})
        self.assertEqual(sum(data["by_quadrant"].values()), data["total_tasks"])
        self.assertEqual(sum(data["by_status"].values()), data["total_tasks"])

    def test_stats_empty(self):
        with patch("main.tasks_db", []):
            data = client.get("/tasks/stats").json()
            self.assertEqual(data["total_tasks"], 0)
            self.assertEqual(sum(data["by_quadrant"].values()), 0)

    def test_completed(self):
        self.assertEqual(client.get("/tasks/status/completed").json()["count"], 1)

    def test_pending(self):
        self.assertEqual(client.get("/tasks/status/pending").json()["count"], 3)

    def test_invalid_status(self):
        self.assertEqual(client.get("/tasks/status/unknown").status_code, 404)

    def test_search(self):
        response = client.get("/tasks/search", params={"q": "ПРОЕКТ"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)

    def test_search_description(self):
        self.assertEqual(client.get("/tasks/search", params={"q": "попробовать"}).json()["count"], 1)

    def test_short_query(self):
        self.assertEqual(client.get("/tasks/search", params={"q": "а"}).status_code, 422)

    def test_search_not_found(self):
        self.assertEqual(client.get("/tasks/search", params={"q": "несуществующее"}).status_code, 404)

    def test_missing_query(self):
        self.assertEqual(client.get("/tasks/search").status_code, 422)


if __name__ == "__main__":
    unittest.main()
