# Inspecting an open-weight model

Last verified: 2026-12-27
Checked: what gguf-radar and modelscan cover, from their READMEs.
Not re-checked: the general statements about attacks and interpretability.

Before you point an agent at a community quant, fine-tune or modified checkpoint, look at what is inside the file. Tools are in the [model tools catalogue](../catalogue/model-tools.md).

## Audit the chat template

`.safetensors` files do not run code on load, unlike pickle files. That leaves the **Jinja2 `chat_template`** inside a GGUF file or `tokenizer_config.json` as a target. A changed template can add hidden system prompts, conditional triggers or template injection, while the weights and standard benchmarks look normal.

1. Extract the template of the third-party file, for example with `gguf-radar extract-template`.
2. Compare it with the template in the official base repository.
3. Read every difference. Do this **before** you serve the model to an agent with tool access.
4. For old `.pt` and `.bin` files, also scan for unsafe pickle content with `modelscan`.

## Look inside the model

Use activation tracing to see how a model reaches an answer, or where refusals and hallucinations start.

| Question | Start with |
|---|---|
| What does this layer do on my prompt, and what if I change it? | nnsight, or TransformerLens on supported architectures |
| Which readable features are active? | SAELens to train or load autoencoders; Neuronpedia to browse them |
| Which path of features produced this answer? | circuit-tracer, if transcoders exist for the model |

To change a model instead of reading it, see [Model adaptation](model-adaptation.md).
