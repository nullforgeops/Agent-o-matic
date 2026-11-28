# Agent-O-Matic

Self-hosted, local-first agent orchestration. Provider-agnostic and policy-driven.

## v0.2 dry-run foundation

Python 3.11+, SQLite, no third-party dependencies. The CLI stores tasks and validates policy; it does **not** launch agents, execute commands, contact GitHub or expose a network service.

```sh
python -m agentomatic --db ./state/tasks.db submit --repo owner/example --objective "Review tests"
python -m agentomatic --db ./state/tasks.db list
python -m unittest discover -s tests -v
```

The explicit simulation worker records a dry-run in a separate SQLite table, preserving the original queue and existing databases. It never executes the objective, starts a subprocess or contacts a provider. A successful simulation is not a successful agent task or test result.

## Simulate one queued task

```sh
python -m agentomatic --db ./state/tasks.db simulate-once
python -m agentomatic --db ./state/tasks.db simulation-status
```

`list` shows original task records; `simulation-status` shows simulation progress. Atomic claims prevent simultaneous ownership, expired leases can be reclaimed up to the stored attempt limit, and stale tokens cannot complete a reclaimed task. Expiry uses wall-clock time; exhausted tasks are marked on the next claim. These are simulation controls, not a real sandbox or execution timeout.

## Roadmap

1. Durable task queue and strict policy contract (implemented).
2. Explicit dry-run worker with bounded attempts, leases and crash recovery (implemented; scheduler pending).
3. Rootless isolated runners, restricted filesystem and externally enforced egress.
4. Provider adapters and scoped, temporary credentials supplied by an external broker.
5. Independent test gate, PR publishing and optional protected-branch automerge.
6. Authenticated control UI, metrics and operator-controlled kill switch.

No production credentials, Docker socket, host SSH keys or deployment permissions for agents. Agent output and repository content are untrusted. Keep runtime state outside Git. See SECURITY.md.
