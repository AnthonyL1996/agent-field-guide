# Connecting agents to services

Last verified: 2026-12-27
Checked: only what the integrations catalogue marks as checked.
Not re-checked: the vendor prices, limits and access rules on this page. Treat them as unverified.

Tools, licences and plan limits are in the [integrations catalogue](../catalogue/integrations.md).

## Infrastructure

- **Cloudflare:** use the `cf` or `wrangler` CLI in coding agents, and the hosted MCP servers for OAuth chat clients. Scope tokens per zone and resource.
- **Proxmox VE:** we know of no official MCP server. Skip community ones for a production homelab. Inspect with a read-only token (`PVEAuditor`) and make changes through Terraform with a reviewed plan.
- **GitHub and Kubernetes:** prefer `gh` and `kubectl` in a shell. Otherwise run the MCP server read-only, with an account that cannot read `secrets`.

## Email

Give the agent its own inbox. Never connect a personal Gmail or Outlook account. Options: plain IMAP and SMTP, Resend, AgentMail, or Cloudflare Email Routing (free inbound) with Email Sending (Workers Paid, USD 5 a month with 3,000 emails).

## Notes

- **Obsidian:** plain Markdown files plus Git. No MCP needed.
- **Notion:** the hosted server at `https://mcp.notion.com/mcp`. The local `makenotion/notion-mcp-server` is deprecated.
- **Self-hosted:** SiYuan or Memos.

## Social media and search

- **Open or free APIs:** Bluesky (AT Protocol), Mastodon, Telegram, Discord, Slack.
- **Restricted or paid:** X API v2 (no free tier, pay per use) and Reddit (approval for non-commercial use only).
- Use Postiz as a draft-only buffer, so that a person publishes. Use SearXNG for self-hosted search with JSON output.

Bank and broker entries are [parked](../catalogue/parked.md), together with the safety rules for them.
