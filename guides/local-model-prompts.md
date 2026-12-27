# Adapting prompts for a local model

Last verified: 2026-12-26
Checked: the `max_tokens` note, against the vLLM recipe.
Not re-checked: the rest, which is our advice.

- Name a worker limit that your KV cache can serve. "Use 30 agents" will not work.
- State the exact verify command. Do not rely on the model to infer it.
- Split long audits into one file or module per fresh session.
- Require a structured report (a schema or fixed headings) and reject output that does not parse.
- Remove auto-merge and bulk-close steps.
- Check the tool-call error rate on your eval before and after each model or parser change.
- If thinking is on by default, allow enough `max_tokens`. Otherwise the reasoning can use the whole budget and the answer comes back empty ([V4.1 Flash recipe](https://recipes.vllm.ai/deepseek-ai/DeepSeek-V4.1-Flash)).
