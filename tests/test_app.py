from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app import create_app


class TaskAppTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self.temp_dir.name) / "test_tasks.db"
        self.app = create_app({"TESTING": True, "DATABASE": str(db_path)})
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_index_and_health(self) -> None:
        index_res = self.client.get("/")
        self.assertEqual(index_res.status_code, 200)
        self.assertIn(b"TaskFlow", index_res.data)

        health_res = self.client.get("/health")
        self.assertEqual(health_res.status_code, 200)
        self.assertEqual(health_res.get_json(), {"status": "ok"})

    def test_create_list_filter_update_delete_task(self) -> None:
        create_res = self.client.post(
            "/api/tasks",
            json={"title": "  Write unit tests  ", "priority": "high"},
        )
        self.assertEqual(create_res.status_code, 201)
        task = create_res.get_json()["task"]
        self.assertEqual(task["title"], "Write unit tests")
        self.assertEqual(task["priority"], "high")
        self.assertFalse(task["completed"])

        list_active = self.client.get("/api/tasks?status=active")
        self.assertEqual(list_active.status_code, 200)
        self.assertEqual(len(list_active.get_json()["tasks"]), 1)

        patch_res = self.client.patch(
            f"/api/tasks/{task['id']}",
            json={"completed": True, "priority": "low"},
        )
        self.assertEqual(patch_res.status_code, 200)
        updated = patch_res.get_json()["task"]
        self.assertTrue(updated["completed"])
        self.assertEqual(updated["priority"], "low")

        list_completed = self.client.get("/api/tasks?status=completed")
        self.assertEqual(len(list_completed.get_json()["tasks"]), 1)
        list_active_after = self.client.get("/api/tasks?status=active")
        self.assertEqual(len(list_active_after.get_json()["tasks"]), 0)

        delete_res = self.client.delete(f"/api/tasks/{task['id']}")
        self.assertEqual(delete_res.status_code, 200)
        self.assertEqual(delete_res.get_json(), {"deleted": task["id"]})

        missing_delete = self.client.delete(f"/api/tasks/{task['id']}")
        self.assertEqual(missing_delete.status_code, 404)

    def test_validation_errors(self) -> None:
        empty_title = self.client.post("/api/tasks", json={"title": "   "})
        self.assertEqual(empty_title.status_code, 400)

        bad_priority = self.client.post(
            "/api/tasks",
            json={"title": "Valid", "priority": "urgent"},
        )
        self.assertEqual(bad_priority.status_code, 400)

        bad_filter = self.client.get("/api/tasks?status=archived")
        self.assertEqual(bad_filter.status_code, 400)

        missing_patch = self.client.patch("/api/tasks/999", json={"completed": True})
        self.assertEqual(missing_patch.status_code, 404)


if __name__ == "__main__":
    unittest.main()
