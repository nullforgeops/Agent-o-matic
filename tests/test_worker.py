import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from agentomatic.core import Policy, TaskStore
from agentomatic.worker import DryRunWorker


class WorkerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = TaskStore(Path(temp.name) / 'tasks.db')
        self.now = 100.0
        self.worker = DryRunWorker(self.store, lambda: self.now)
        self.task = self.store.submit('owner/repo', 'simulate only', Policy(2, 5))

    def test_run_once(self):
        self.assertEqual(self.worker.run_once(), {'id': self.task, 'status': 'simulated'})
        self.assertEqual(self.worker.run_once(), {'status': 'idle'})
        self.assertEqual(self.worker.status()[0]['attempts'], 1)

    def test_expiry_and_stale_token(self):
        first = self.worker.claim()
        self.assertIsNone(self.worker.claim())
        self.now = 105
        self.assertFalse(self.worker.finish(*first))
        second = self.worker.claim()
        self.assertNotEqual(first, second)
        self.assertFalse(self.worker.finish(*first))
        self.assertTrue(self.worker.finish(*second))

    def test_exhaustion(self):
        self.worker.claim()
        self.now = 105
        self.worker.claim()
        self.now = 110
        self.assertIsNone(self.worker.claim())
        self.assertEqual(self.worker.status()[0]['status'], 'exhausted')

    def test_concurrent_claim(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            claims = list(pool.map(lambda _: self.worker.claim(), range(4)))
        self.assertEqual(sum(c is not None for c in claims), 1)

    def test_restart(self):
        self.worker.claim()
        restarted = DryRunWorker(TaskStore(self.store.db), lambda: 106)
        self.assertEqual(restarted.run_once()['status'], 'simulated')
        self.assertEqual(restarted.status()[0]['attempts'], 2)
