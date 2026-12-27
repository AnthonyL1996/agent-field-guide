# Changing an open-weight model

Last verified: 2026-12-27
Checked: all figures for both Inkling models, against copies of their model cards dated 9 and 26 December 2026.
Not re-checked: the general advice, and the TRL documentation link.

Do not pay for RL when a prompt fix or a small weight edit solves the problem. All results below come from the authors of the models. Nobody independent has confirmed them as far as we know.

| Step | Mechanism | Example | When it fits |
|---|---|---|---|
| **0. Prompt and effort** | System prompt, `AGENTS.md`, `reasoning_effort` | The base model | Free and reversible |
| **1. Weight edit** | Closed-form rank-1 edit of a few BF16 attention layers; no gradient steps | [Inkling-2-Mini-Thinkingless](https://huggingface.co/Ash-Eriga/Inkling-2-Mini-Thinkingless): 5 `attn.wo_ud` layers, experts untouched | Narrow internal behaviour (circular overthinking, refusal, slop) on about 1 GPU |
| **2. RL in your harness** | LoRA trained with [TRL AsyncGRPO](https://huggingface.co/docs/trl/main/en/async_grpo_trainer) on sandboxed [Harbor](https://github.com/harbor-framework/harbor) rollouts | [Inkling-2-Mini-pi-adapted](https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted): `r=32` LoRA, rewarded for verified results and for fewer tool calls and tokens | High-volume agent loops, where fewer calls and timeouts pay for the training |

## Reported results

- **Thinkingless:** 35% fewer GPQA thinking tokens at `high` effort. On LiveCodeBench v6 at `xhigh`, +4.0 points, which is not significant (`p = 0.167`, one seed).
- **pi-adapted:** 22–33% fewer tool calls and 38–40% fewer output tokens. On Terminal-Bench 2.1, +12.7 ± 6.4 points with 1 hour per task, but only +3.0 ± 4.7 with 4 hours, which is not significant.

## Before you ship a changed model

- **Prefer reversible steering first**, with `repeng` or `nnsight`.
- **Treat refusal removal as surgery.** Plain vector subtraction changes weight norms. It may harm coding ability or cause endless reasoning loops. Prefer norm-preserving or KL-constrained methods.
- **Use a control.** For weight edits, test an orthogonal vector of the same norm, as Thinkingless does. The gain should disappear.
- **Report a tight and a generous time limit.** RL in a harness can cut timeouts without raising accuracy when time is not the limit. Compare base and adapted models in pairs, under both limits.
- **Measure KL and drafter acceptance** if you use speculative decoding. Low KL and flat acceptance were seen together in one [follow-up run](self-hosting-serving.md#speculative-decoding-with-a-lora). We expect a large KL drift to hurt a frozen drafter, but have no source for that.
- **Gate every checkpoint** on a tool-calling smoke test and an eval built from your own failures ([audit prompts](https://github.com/AnthonyL1996/not-for-humans/blob/main/prompts/maintenance-audits.md)).

Tools for steps 1 and 2 are in the [model tools catalogue](../catalogue/model-tools.md).
