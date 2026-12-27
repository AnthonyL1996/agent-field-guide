# vLLM Compose templates

**We have not run these files.** CI checks only that they parse, pin an image tag and bind to `127.0.0.1`. It has no GPU. Test tool calling yourself before you start several agents.

| File | For |
|---|---|
| [docker-compose.vllm-4xa100.yml](docker-compose.vllm-4xa100.yml) | 4x A100 80GB, BF16, Qwen3-Coder-30B by default |
| [docker-compose.vllm-agent.yml](docker-compose.vllm-agent.yml) | DeepSeek-V4-Flash with FP8 on Hopper or Blackwell |

- Set `HF_TOKEN` and `VLLM_API_KEY` in your environment, not in the files.
- The API key covers only some endpoints. Do not publish the port without a reverse proxy or firewall.
- These files are under the [MIT licence](LICENSE), unlike the rest of this repository.

See [Hardware tiers](../guides/self-hosting-hardware.md) and [Serving](../guides/self-hosting-serving.md).
