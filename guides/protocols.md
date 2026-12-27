# Protocols: CLI, MCP, A2A and AG-UI

Last verified: 2026-12-27
Checked: tool search in the Claude docs, A2A governance and the AG-UI event count.
Not re-checked: the MCP and FastMCP descriptions. The choices are our advice.

A protocol does not solve prompt injection. Untrusted input (email, web, social media), private data and a way to send data out form the [lethal trifecta](https://github.com/AnthonyL1996/not-for-humans/blob/main/01-substrate-os/security.md), whether the transport is MCP, a CLI or REST.

| Need | Use |
|---|---|
| The agent has a shell | The native CLI: `gh`, `cf` or `wrangler`, `kubectl`, `psql` |
| No shell, remote OAuth, or a typed business API | [MCP](https://github.com/modelcontextprotocol/servers), for example built with [FastMCP](https://github.com/PrefectHQ/fastmcp) |
| Delegation between agents of different vendors | [A2A](https://github.com/a2aproject/A2A) |
| Streaming agent events to a user interface | [AG-UI](https://github.com/ag-ui-protocol/ag-ui) |

- **CLI over MCP.** A CLI loads no tool schema into the context. A client without tool search loads every MCP schema up front, so measure yours. [Claude's tool search](https://code.claude.com/docs/en/agent-sdk/tool-search) defers loading by default.
- **A2A** is more than a solo or homelab setup needs. Use local subagents or plain HTTP.

Licences and caveats are in the [integrations catalogue](../catalogue/integrations.md).
