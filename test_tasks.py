import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("tasks.py")


class TaskCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "tasks.json"

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), "--file", str(self.path), *args], capture_output=True, text=True)

    def test_add_list_and_complete_persist_across_processes(self):
        self.assertEqual(self.run_cli("add", "Review project").returncode, 0)
        self.assertIn("1. [ ] Review project", self.run_cli("list").stdout)
        self.assertEqual(self.run_cli("done", "1").returncode, 0)
        self.assertIn("1. [x] Review project", self.run_cli("list").stdout)
        self.assertTrue(json.loads(self.path.read_text())[0]["done"])

    def test_missing_task_and_blank_title_do_not_write(self):
        self.assertNotEqual(self.run_cli("done", "7").returncode, 0)
        self.assertNotEqual(self.run_cli("reopen", "7").returncode, 0)
        self.assertNotEqual(self.run_cli("add", "  ").returncode, 0)
        self.assertFalse(self.path.exists())

    def test_filter_and_reopen_tasks_from_existing_file(self):
        self.path.write_text(json.dumps([
            {"id": 1, "title": "Review release", "done": True},
            {"id": 2, "title": "Run demo", "done": False},
        ]), encoding="utf-8")
        self.assertEqual(self.run_cli("list", "--pending").stdout.strip(), "2. [ ] Run demo")
        self.assertEqual(self.run_cli("list", "--done").stdout.strip(), "1. [x] Review release")
        self.assertNotEqual(self.run_cli("list", "--pending", "--done").returncode, 0)
        self.assertEqual(self.run_cli("reopen", "1").returncode, 0)
        self.assertIn("1. [ ] Review release", self.run_cli("list", "--pending").stdout)
        self.assertEqual(self.run_cli("list", "--done").stdout.strip(), "No completed tasks.")

    def test_project_labels_combine_with_status_filters(self):
        self.assertEqual(self.run_cli("add", "Check service", "--project", " AI Lab ").returncode, 0)
        self.assertEqual(self.run_cli("add", "Write README", "--project", "AI Lab").returncode, 0)
        self.assertEqual(self.run_cli("add", "Update notes", "--project", "Research").returncode, 0)
        self.assertEqual(self.run_cli("done", "2").returncode, 0)

        self.assertEqual(self.run_cli("list", "--pending", "--project", "ai lab").stdout.strip(),
                         "1. [ ] [AI Lab] Check service")
        self.assertEqual(self.run_cli("list", "--done", "--project", "AI LAB").stdout.strip(),
                         "2. [x] [AI Lab] Write README")

    def test_assign_and_clear_project_on_existing_task(self):
        existing_task = {"id": 7, "title": "Review release", "done": True}
        self.path.write_text(json.dumps([existing_task]), encoding="utf-8")
        self.assertNotEqual(self.run_cli("project", "7", "  ").returncode, 0)
        self.assertNotEqual(self.run_cli("project", "7", "Research", "--clear").returncode, 0)
        self.assertEqual(json.loads(self.path.read_text()), [existing_task])

        self.assertEqual(self.run_cli("project", "7", "Research").returncode, 0)
        self.assertEqual(self.run_cli("project", "7", "AI Lab").returncode, 0)
        self.assertEqual(self.run_cli("list", "--project", "AI Lab").stdout.strip(),
                         "7. [x] [AI Lab] Review release")
        self.assertEqual(self.run_cli("project", "7", "--clear").returncode, 0)
        self.assertEqual(json.loads(self.path.read_text()), [existing_task])

    def test_bad_json_is_preserved(self):
        self.path.write_text("not json", encoding="utf-8")
        self.assertNotEqual(self.run_cli("add", "A").returncode, 0)
        self.assertEqual(self.path.read_text(), "not json")


if __name__ == "__main__":
    unittest.main()
