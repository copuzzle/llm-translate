[简体中文历史记录](README.zh-CN.md) | **English**

# Benchmark results archive

Results are dated experimental evidence. Current runtime and setup instructions
live in [runtime and models](../../docs/en/runtime.md); use the
[benchmark guide](../README.md) for new runs.

The b13043 run with Qwen3.5-9B judging compared Hy-MT3-7B against HY-MT1.5-1.8B
on 40 segments. Consistent two-round preferences were 24 wins for 7B, 5 for 1.8B,
2 ties and 9 inconsistent decisions. This supports the current default on this
corpus, rather than a general guarantee of translation accuracy. The 1.8B-generation
comparison was not rejudged in this run. References derived from revised older
outputs bias overlap metrics; they should not override blind quality assessment.

| Directory / file | Contents |
|---|---|
| 2026-12-07_b13043_qwen3.5-9b/ | Five model metric records; judge_7b_vs_18b.json contains the pairwise verdicts |
| 2026-12-07_hy-mt3-7b_vs_hy-mt1.5/ | Earlier 7B comparison with original metadata |
| 2026-12-07_18b_vs_18b/ | Earlier same-size comparison with original metadata |
| memory.json | Historical memory measurements |

Each run retains source, reference, model output, latency and judging metadata.
Some earlier measurements used a different runtime/offload configuration, so their
RSS/footprint values must not be presented as current memory requirements. Current
b13043 memory figures have not been remeasured. Preserve archived identifiers and
reports for reproducibility. See the Chinese archive for the original detailed
analysis. Structural document audit, translation accuracy and visual acceptance
remain separate checks; no new live-model evaluation was performed for the
international documentation update.
