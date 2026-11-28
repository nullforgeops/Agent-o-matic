import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from agentomatic.core import Policy, TaskStore

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / "nested" / "queue.db"
        self.store = TaskStore(self.db)

    def test_persistence_and_order(self):
        first = self.store.submit("owner/repo", "Review tests", Policy())
        second = self.store.submit("owner/repo", "Add tests", Policy(2, 60))
        rows = TaskStore(self.db).list_tasks()
        self.assertEqual([r["id"] for r in rows], [first, second])
        self.assertEqual(rows[0]["status"], "queued")
        self.assertEqual(rows[1]["policy"]["max_iterations"], 2)

    def test_policy_denies_unsafe_values(self):
        for kwargs in ({"max_iterations": 0}, {"max_iterations": True},
                       {"timeout_seconds": 3601}, {"require_tests": False},
                       {"automerge": True}, {"production_access": True}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                Policy(**kwargs)

    def test_invalid_tasks(self):
        for repo, objective in (("../repo", "x"), ("owner/..", "x"),
                                ("https://github.com/a/b", "x"), ("a/b", " ")):
            with self.subTest(repo=repo), self.assertRaises(ValueError):
                self.store.submit(repo, objective, Policy())
        self.assertEqual(self.store.list_tasks(), [])

    def test_cli(self):
        base = [sys.executable, "-m", "agentomatic", "--db", str(self.db)]
        result = subprocess.run(base + ["submit", "--repo", "a/b", "--objective", "test"],
                                check=True, capture_output=True, text=True)
        task_id = json.loads(result.stdout)["id"]
        result = subprocess.run(base + ["list"], check=True, capture_output=True, text=True)
        self.assertEqual(json.loads(result.stdout)[0]["id"], task_id)

if __name__ == "__main__":
    unittest.main()
