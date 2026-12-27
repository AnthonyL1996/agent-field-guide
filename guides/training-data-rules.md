# Rules for training data

Last verified: 2026-12-27
Not re-checked: the DensePose example. The rules are our advice.

Sources are in the [training data catalogue](../catalogue/training-data.md).

- **Prefer data with a verifier.** Scale up synthetic trajectories only behind a deterministic check: Docker tests, sanitizer crashes, the Lean 4 kernel, Verilator or `ngspice`, or physics simulation.
- **Separate licence tiers in your manifest.** Keep permissive (`MIT`, `Apache-2.0`, `CC-BY`, `ODC-By`), copyleft or share-alike (`SA`, `AGPL`, `GPL`) and non-commercial (`NC`, data-use agreements) sources apart.
- **Check two licences:** that of the wrapper repository and that of the data inside it.
- **Keep evals out of training.** Never train on held-out tasks or canary strings.
- **Confirm that the data exists before you build a pipeline.** Papers often release none. For example, our older page in not-for-humans says that *DensePose From WiFi* ([arXiv:2301.00250](https://arxiv.org/abs/2301.00250)) never released its dataset or official code, and that popular GitHub clones had no working weights. Check checksums and sample records first.
