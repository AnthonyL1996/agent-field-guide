# Serving models for parallel agents

Last verified: 2026-12-27
Checked: the benchmark figures (copy of 26 December) and the speculative decoding figures (copy of 9 December).
Not re-checked: the vLLM flags and the prefix-caching documentation. We have not run any of this ourselves.

## Engine

Use [vLLM](https://docs.vllm.ai/) or SGLang for parallel agents. In [one H100 benchmark](https://winder.ai/vllm-vs-ollama-vs-sglang-llm-inference-comparison/) with a 27B model and 10 concurrent requests, the best and worst setups were about 19 times apart. Engine and quantisation both differed, and Ollama served this model one request at a time, so do not read it as a pure engine comparison.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/inference-throughput-dark.svg">
  <img alt="Output tokens per second at 10 concurrent requests: SGLang 627 and vLLM 589 with FP8, llama.cpp 138 and Ollama 33 with Q8_0 GGUF" src="../assets/diagrams/inference-throughput-light.svg" width="100%">
</picture>

For one stream, `llama.cpp` is competitive (our opinion). For models larger than VRAM, see colibri and ktransformers in the [inference catalogue](../catalogue/inference.md). The same page lists consumer-GPU recipes and a benchmark suite.

## Settings that matter for agents

- **Prefix caching** (`--enable-prefix-caching`): agents resend the same system prompt, `AGENTS.md` and files on every turn ([vLLM docs](https://docs.vllm.ai/en/latest/features/automatic_prefix_caching/)).
- **Chunked prefill** (`--enable-chunked-prefill`): keeps one agent that reads a large file from stalling the short tool calls of others.
- **Tool-call parser** (`--enable-auto-tool-choice` and the right `--tool-call-parser`): run a tool-calling smoke test on your exact engine version before you start multi-step loops.

## Speculative decoding with a LoRA

The model card of [Inkling-2-Mini-pi-adapted](https://huggingface.co/harness-hub/Inkling-2-Mini-pi-adapted) reports two separate results. Do not combine them.

| Result | Belongs to |
|---|---|
| 2.1x faster at 1 request. At 64 requests, 1.2x per request and 1.45x in total | The released adapter |
| KL of 0.002–0.004 nats per token to the base model, and acceptance length of 3.21 ± 0.04 with a frozen drafter | A follow-up training run, not released |

The released adapter kept 97% of the base model's acceptance length (2.82 against 2.90). Its KL is not reported.

## Templates

Neither file has been run by us. Both bind the port to `127.0.0.1`; keep it that way unless a reverse proxy or firewall protects it. Details are in the [templates README](../templates/README.md).

- [4x A100 80GB](../templates/docker-compose.vllm-4xa100.yml)
- [DeepSeek on Hopper or Blackwell](../templates/docker-compose.vllm-agent.yml)
