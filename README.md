# agent-field-guide

**A dated reference for people who run coding agents:** tools, licences, self-hosting and security.

Every catalogue entry says when it was checked and what was read. If nobody checked it, it says "unverified".
A weekly job is set up to look for changed licences, archived repositories and dead links. It has not run live yet.

This is the reference part of [not-for-humans](https://github.com/AnthonyL1996/not-for-humans), the playbook on how to run agents. For one database per Git worktree, see [worktree-db](https://github.com/AnthonyL1996/worktree-db).

## Catalogue

Inclusion is not an endorsement. The tables are generated from [data/](data/README.md).

| Page | Contents |
|---|---|
| [Orchestrators](catalogue/orchestrators.md) | Boards, workflows, worktree tools, harnesses |
| [Runtimes and evals](catalogue/runtimes-and-evals.md) | Durable runtimes, data and eval tools |
| [Integrations](catalogue/integrations.md) | Protocols, aggregators, infrastructure, email, notes, search |
| [Training data](catalogue/training-data.md) | Datasets and environments, with licence traps |
| [Model tools](catalogue/model-tools.md) | Template audit, interpretability, weight editing |
| [Security tools](catalogue/security-tools.md) | Frameworks, scanners, sandboxes, binary analysis |
| [Inference](catalogue/inference.md) | Serving, offload, benchmarks, models |
| [Parked, not maintained](catalogue/parked.md) | Banks, brokers, firmware lab, RF sensing, materials physics |

## Guides

| Topic | Page |
|---|---|
| Self-hosting | [Hardware tiers](guides/self-hosting-hardware.md), [serving](guides/self-hosting-serving.md), [moving from a cloud service](guides/moving-to-self-hosting.md) |
| Local models | [Prompts](guides/local-model-prompts.md), [inspecting a model](guides/model-introspection.md), [changing a model](guides/model-adaptation.md) |
| Security | [Authorised testing](guides/cybersecurity.md), [server hardening](guides/gpu-server-hardening.md) |
| Tools | [Choosing an orchestrator](guides/choosing-an-orchestrator.md), [protocols](guides/protocols.md), [integrations](guides/integrations.md) |
| Data | [Rules for training data](guides/training-data-rules.md) |

## Templates

Two vLLM Compose files, [for 4x A100](templates/docker-compose.vllm-4xa100.yml) and [for DeepSeek on newer GPUs](templates/docker-compose.vllm-agent.yml). We have **not** run them: read the [notes](templates/README.md).

## How the checks work

| Command | What it does |
|---|---|
| `python scripts/render.py` | Generates `catalogue/` from `data/` |
| `python scripts/check.py` | Offline checks. Warns about active entries and guides older than 90 days |
| `python scripts/check_remote.py` | Compares licence files, archive flags and links with the live sites. Set `GITHUB_TOKEN` for the API limit |
| `python scripts/mutate.py` | Breaks a copy of the repository on purpose and confirms that the offline checks fail |

The remote check runs every Monday and on demand. It writes a report to the job summary, and does not open issues or commit. The job is red for a finding, and also if something could not be checked. GitHub may [disable scheduled workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) in a public repository without recent activity.

What the checks cannot show: that a caveat is still true, or that a tool is good.

## Licence

- **Everything outside `templates/`:** [MIT + NO CLAUDE (MITNC-1.0)](LICENSE). Anthropic, its affiliates and anyone acting for them get no rights. Everyone else gets MIT-style rights, must keep the notice and Section 2 on copies, and may not knowingly pass the work to an excluded party. Using it with your own tools, including Claude, for your own purposes is allowed (Section 2(c)). Source-available, not OSI open source.
- **`templates/`:** [MIT](templates/LICENSE).

The text is [version 1.0 from the-shop/mitnc](https://github.com/the-shop/mitnc/blob/v1.1/versions/MITNC-1.0/LICENSE). Diagrams follow the [diagram-design](https://github.com/cathrynlavery/diagram-design) system. Neither licence covers the third-party works linked here.
