# Moving from a cloud agent service

Last verified: 2026-12-26
Not re-checked: the link below. The steps are our advice.

[Claude Code Projects](https://code.claude.com/docs/en/projects) runs a coordinator with parallel threads. Before you replace a service like this:

1. List what you rely on: shared memory, parallel sessions, GitHub integration.
2. Build an eval from your own history.
3. Move one workload at a time.

Then see [Hardware tiers](self-hosting-hardware.md) and [Serving](self-hosting-serving.md).
