# Security design

The current release is a local queue only; it does not execute tasks. Stored policy is not an isolation mechanism.

Future execution requires externally enforced limits, a non-root isolated worker, no host Docker socket, no host credentials, and deny-by-default egress with explicitly approved destinations. The trusted controller owns policies and credentials; a worker cannot change them. A GitHub credential must be repository-scoped, short-lived and exclude deployments and administrative operations. Prefer a separate publisher identity over giving agents write tokens.

Treat repository files, prompts and tool output as untrusted data. Never rely on model compliance for isolation. Only independent validation and operator-approved policy can authorize publishing or merging. Keep secrets out of prompts, logs, worktrees and Git. Allowed destinations can still be used for exfiltration; minimize data and permissions.

Do not expose a future control API publicly without authentication and authorization. The operator must be able to stop execution from outside the sandbox. No autonomous execution is authorized by this foundation.
