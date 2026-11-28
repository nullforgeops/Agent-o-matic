import re
import sqlite3
from contextlib import closing
from dataclasses import asdict, dataclass
from pathlib import Path
from uuid import uuid4
import json

_REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}")

@dataclass(frozen=True)
class Policy:
    max_iterations: int = 3
    timeout_seconds: int = 600
    require_tests: bool = True
    automerge: bool = False
    production_access: bool = False

    def __post_init__(self):
        if type(self.max_iterations) is not int or not 1 <= self.max_iterations <= 10:
            raise ValueError("max_iterations must be an integer from 1 to 10")
        if type(self.timeout_seconds) is not int or not 1 <= self.timeout_seconds <= 3600:
            raise ValueError("timeout_seconds must be an integer from 1 to 3600")
        if self.require_tests is not True or self.automerge is not False or self.production_access is not False:
            raise ValueError("initial policy requires tests and forbids automerge and production access")

class TaskStore:
    def __init__(self, db: Path):
        self.db = Path(db)
        self.db.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as conn, conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY, repository TEXT NOT NULL, objective TEXT NOT NULL,
                policy TEXT NOT NULL, status TEXT NOT NULL CHECK(status = 'queued'),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")

    def _connect(self):
        conn = sqlite3.connect(self.db, timeout=5)
        conn.row_factory = sqlite3.Row
        return conn

    def submit(self, repository: str, objective: str, policy: Policy) -> str:
        if not isinstance(repository, str) or not _REPO.fullmatch(repository) or repository.split("/")[1] in {".", ".."}:
            raise ValueError("repository must be owner/name")
        if not isinstance(objective, str) or not objective.strip() or len(objective) > 4096:
            raise ValueError("objective must contain 1 to 4096 characters")
        if type(policy) is not Policy:
            raise ValueError("policy must be a validated Policy")
        task_id = uuid4().hex
        with closing(self._connect()) as conn, conn:
            conn.execute("INSERT INTO tasks (id, repository, objective, policy, status) VALUES (?, ?, ?, ?, 'queued')",
                         (task_id, repository, objective.strip(), json.dumps(asdict(policy), sort_keys=True)))
        return task_id

    def list_tasks(self):
        with closing(self._connect()) as conn:
            rows = conn.execute("SELECT * FROM tasks ORDER BY rowid").fetchall()
        return [dict(row, policy=json.loads(row["policy"])) for row in rows]
