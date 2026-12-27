# Agents for authorised security testing

Last verified: 2026-12-27
Checked: tool claims in the security catalogue, as marked there.
Not re-checked: the OWASP, MITRE and NIST pages, and which repositories are archived. The method is our advice.

Only for **authorised penetration testing, red-teaming, vulnerability research and hardening**. Never point an autonomous offensive tool at a system without written scope and hard technical limits.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/security-defense-in-depth-dark.svg">
  <img alt="Four layers of defence: hardware and GPU attestation, kernel and microVM isolation, an external proxy that enforces scope, and an authorised red and blue loop" src="../assets/diagrams/security-defense-in-depth-light.svg" width="100%">
</picture>

## Method

1. **Enforce the rules of engagement outside the model.** Put target allowlists, rate limits, method limits and credentials in the egress proxy or a CLI wrapper. A system prompt is not a boundary. See the [OWASP agentic risks](https://genai.owasp.org/) `ASI01` to `ASI10`.
2. **Verify in three stages.**
   - *Read-only recon:* analyse code and exposed surface, and keep state in files.
   - *Isolated reproduction:* run the target in a disposable container or microVM, with no production egress and no host credentials.
   - *Proof:* report a finding only with a replayable script, test or crash input that fails before the fix and passes after it.
3. **Split attacker and verifier.** Ask a fresh agent to disprove each finding before you report it.
4. **Scan first, then use the model.** Let SAST and DAST tools scan exhaustively. Spend tokens on reachability, proof, custom rules and patches.

## Threat models

- [MITRE ATT&CK](https://attack.mitre.org/): adversary tactics and techniques.
- [MITRE ATLAS](https://atlas.mitre.org/): threats against AI systems, such as prompt injection, poisoning and extraction.
- [OWASP GenAI](https://genai.owasp.org/): `LLM01` to `LLM10`, and agentic risks from goal hijack and tool misuse to rogue agents.
- [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework): govern, map, measure, manage.

## Traps

- **Archived repositories.** According to our older page in not-for-humans, `aliasrobotics/cai`, `google/oss-fuzz-gen` and the standalone `semgrep/mcp` are archived. Do not build on them.
- **Unvetted skill packs.** Large uncurated collections, such as unofficial `Anthropic-Cybersecurity-Skills` dumps, can carry prompt injection (`ASI04`).
- **Chat-only wrappers** (our opinion). Prefer deterministic tools, a verifier and proof by exploitation.

Tools are in the [security catalogue](../catalogue/security-tools.md). For servers, see [Server hardening](gpu-server-hardening.md).
