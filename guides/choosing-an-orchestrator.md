# Choosing an orchestrator

Last verified: 2026-12-27
Not re-checked: this page is our opinion. Facts about each tool, and what was checked, are in the [orchestrator catalogue](../catalogue/orchestrators.md).

| Need | Consider |
|---|---|
| Batch refactors or evals on your own GPU server | A shell script, `git worktree`, and mini-swe-agent or OpenCode |
| One or two developers with 2–6 worktrees | t3code or Orca |
| A team that shares CLI subscriptions | Multica inside a hardened VM, or Paperclip for a plain MIT licence and cost limits |
| Repeatable delivery with human gates | LoopForge for coding workflows, or Windmill for general ones |

- Start with the smallest option. A control plane with its own database is one more thing to run.
- For local vLLM or SGLang, start with the minimal harnesses. mini-swe-agent uses only Bash, so it does not depend on a tool-call parser.
- Some projects start sandboxes through the host's Docker socket, or have no sandbox. Read the caveat column first.
- Be careful with bloated prompt packs, rigid state machines and lossy compressors of CLI output. We think that many were built for weaker models and get in the way of current ones. Add such a layer only when your own eval shows a gain.

`BloopAI/vibe-kanban` was removed from the list. Our older page in not-for-humans said that it is being sunset; not re-checked.
