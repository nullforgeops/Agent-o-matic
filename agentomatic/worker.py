"""Durable simulation leases; never invokes an agent or subprocess."""
import json
import time
from contextlib import closing
from uuid import uuid4

from .core import Policy, TaskStore


class DryRunWorker:
    def __init__(self, store: TaskStore, clock=time.time):
        self.store = store
        self.clock = clock
        with closing(store._connect()) as conn, conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS simulations (
                task_id TEXT PRIMARY KEY REFERENCES tasks(id),
                status TEXT NOT NULL CHECK(status IN ('running', 'simulated', 'exhausted')),
                attempts INTEGER NOT NULL CHECK(attempts > 0),
                token TEXT, expires REAL
            )""")

    def claim(self):
        with closing(self.store._connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            now = self.clock()
            rows = conn.execute("""SELECT t.id, t.policy, s.attempts
                FROM tasks t LEFT JOIN simulations s ON t.id = s.task_id
                WHERE s.task_id IS NULL OR (s.status = 'running' AND s.expires <= ?)
                ORDER BY t.rowid""", (now,)).fetchall()
            for row in rows:
                policy = Policy(**json.loads(row['policy']))
                attempts = row['attempts'] or 0
                if attempts >= policy.max_iterations:
                    conn.execute("UPDATE simulations SET status='exhausted', token=NULL, expires=NULL WHERE task_id=?", (row['id'],))
                    continue
                token = uuid4().hex
                conn.execute("""INSERT INTO simulations VALUES (?, 'running', ?, ?, ?)
                    ON CONFLICT(task_id) DO UPDATE SET status='running', attempts=excluded.attempts,
                    token=excluded.token, expires=excluded.expires""",
                    (row['id'], attempts + 1, token, now + policy.timeout_seconds))
                return row['id'], token
            return None

    def finish(self, task_id, token):
        with closing(self.store._connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            changed = conn.execute("""UPDATE simulations SET status='simulated', token=NULL, expires=NULL
                WHERE task_id=? AND token=? AND status='running' AND expires > ?""",
                (task_id, token, self.clock())).rowcount
            return changed == 1

    def run_once(self):
        claim = self.claim()
        if claim is None:
            return {"status": "idle"}
        task_id, token = claim
        return {"id": task_id, "status": "simulated" if self.finish(task_id, token) else "lease_lost"}

    def status(self):
        with closing(self.store._connect()) as conn:
            rows = conn.execute("""SELECT t.id, COALESCE(s.status, 'queued') AS status,
                COALESCE(s.attempts, 0) AS attempts FROM tasks t
                LEFT JOIN simulations s ON t.id=s.task_id ORDER BY t.rowid""").fetchall()
        return [dict(row) for row in rows]
