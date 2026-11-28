import argparse
import json
from pathlib import Path
from .core import Policy, TaskStore

def main(argv=None):
    parser = argparse.ArgumentParser(description="Agent-O-Matic local task queue")
    parser.add_argument("--db", type=Path, default=Path("state/tasks.db"))
    commands = parser.add_subparsers(dest="command", required=True)
    submit = commands.add_parser("submit")
    submit.add_argument("--repo", required=True)
    submit.add_argument("--objective", required=True)
    submit.add_argument("--max-iterations", type=int, default=3)
    submit.add_argument("--timeout-seconds", type=int, default=600)
    commands.add_parser("list")
    args = parser.parse_args(argv)
    try:
        store = TaskStore(args.db)
        if args.command == "submit":
            policy = Policy(args.max_iterations, args.timeout_seconds)
            result = {"id": store.submit(args.repo, args.objective, policy), "status": "queued"}
        else:
            result = store.list_tasks()
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
