# Agent-O-Matic

Self-hosted, local-first agent orchestration. Provider-agnostic and policy-driven.

## v0.1 foundation

Python 3.11+, SQLite, no third-party dependencies. The CLI stores tasks and validates policy; it does **not** launch agents, execute commands, contact GitHub or expose a network service.

```sh
python -m agentomatic --db ./state/tasks.db submit --repo owner/example --objective "Review tests"
python -m agentomatic --db ./state/tasks.db list
python -m unittest discover -s tests -v
```

The queue is durable, but tasks remain queued until a future, separately authorized worker is implemented. Policy limits are stored as intent, not runtime enforcement yet.

## Roadmap

1. Durable task queue and strict policy contract (this PR).
2. Explicit dry-run worker with bounded attempts, leases and crash recovery.
3. Rootless isolated runners, restricted filesystem and externally enforced egress.
4. Provider adapters and scoped, temporary credentials supplied by an external broker.
5. Independent test gate, PR publishing and optional protected-branch automerge.
6. Authenticated control UI, metrics and operator-controlled kill switch.

No production credentials, Docker socket, host SSH keys or deployment permissions for agents. Agent output and repository content are untrusted. Keep runtime state outside Git. See SECURITY.md.
