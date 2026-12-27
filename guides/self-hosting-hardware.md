# Hardware tiers for self-hosted models

Last verified: 2026-12-27
Checked: model sizes, licences and VRAM figures of the two DeepSeek models, from copies of their Hugging Face pages and vLLM recipes dated 11 to 26 December 2026.
Not re-checked: everything else. Worker counts, context sizes and memory headroom are our estimates, not measurements.

Match the model and precision to your GPUs before you plan worker counts.

| Tier | Hardware | Precision | Models for agents | Concurrency (estimate) |
|---|---|---|---|---|
| Consumer | 1–2x 24–48 GB GPUs | 4-bit (AWQ, GPTQ, GGUF), or BF16 for smaller models | [Qwen3-Coder-30B-A3B-Instruct](https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct) (about 16–20 GB at 4-bit; 3B active) | 1–2 workers, 32k–64k context |
| Mid-tier server | 4x A100 80GB (320 GB, Ampere `sm_80`) | BF16, or 4-bit W4A16/AWQ (Marlin); no native FP8 | 30B–70B in BF16, or 120B–250B+ MoE at 4-bit | 4–12+ workers, depending on the model |
| Datacentre | Hopper or Blackwell (H100, H200, GB200) | Native FP8 | [DeepSeek-V4-Flash-0731](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash-0731) or [V4.1-Flash-1214](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214) | Benchmark with your context length |

## DeepSeek sizes

| Model | On disk | VRAM in the vLLM recipe |
|---|---|---|
| V4-Flash-0731 | about 167 GB | 200 GB minimum ([recipe](https://github.com/vllm-project/recipes/blob/main/models/deepseek-ai/DeepSeek-V4-Flash.yaml)) |
| V4.1-Flash-1214 | 510 GB ([Hugging Face API](https://huggingface.co/api/models/deepseek-ai/DeepSeek-V4.1-Flash-1214)) | 614 GB, which is the checkpoint size times 1.2 ([recipe](https://recipes.vllm.ai/deepseek-ai/DeepSeek-V4.1-Flash)) |

## 4x A100 80GB (`sm_80`)

- **No FP8 compute.** vLLM has no FP8 W8A8 support on Ampere. Some FP8 checkpoints still run with weight-only kernels (Marlin), so test yours. The DeepSeek-V4-Flash recipe does not list A100.
- **30B MoE models fit well.** `Qwen3-Coder-30B-A3B-Instruct` in BF16 across four GPUs should use roughly 60 GB for weights and leave roughly 220 GB for the KV cache. The [template](../templates/docker-compose.vllm-4xa100.yml) caps the context at 65,536. Raise `MAX_MODEL_LEN` only after measuring.
- **Very large models do not fit.** `Qwen3-Coder-480B-A35B-Instruct` needs about 960 GB in BF16 or 480 GB in FP8. Use 8x 80 GB GPUs, or strong 4-bit quantisation with little room for the KV cache.
- **Mixed routing.** Our advice: keep the local workers on editing, test fixing and linting. Send only low-volume design or review work to a second model family or an external API.
