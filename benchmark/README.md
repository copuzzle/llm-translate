[简体中文](README.zh-CN.md) | **English**

# Translation model benchmark

Run from the repository root after [installing the runtime and weights](../docs/en/runtime.md).
Use the checked-in corpus/testset.jsonl: 40 technical English segments (16 short,
16 medium, 8 long) with human-revised Chinese references. Rebuilding the corpus
requires local books/* caches and is not necessary for a fresh clone.

```bash
./scripts/model_ctl.sh start hy-mt3-1.8b
./scripts/model_ctl.sh start hy-mt3-7b
.venv/bin/python -m benchmark run hy-mt3-1.8b hy-mt3-7b --out benchmark/results/my-run/results.json
./scripts/model_ctl.sh stop hy-mt3-1.8b
./scripts/model_ctl.sh stop hy-mt3-7b
./scripts/model_ctl.sh start qwen3.5-9b-judge
.venv/bin/python -m benchmark judge hy-mt3-1.8b hy-mt3-7b --results benchmark/results/my-run/results.json
.venv/bin/python -m benchmark report benchmark/results/my-run/results.json
```

Start only services that fit available memory. model_ctl mem or benchmark mem
measures running translators before stopping them; macOS vmmap footprint and RSS
are platform-specific, not model-file sizes. make model-up without MODEL starts
multiple services. Use a new run directory to preserve historical evidence.

## Add a model

1. Obtain licensed GGUF weights, keep the upstream filename and record source/hash.
2. Add label, gguf, port, context, slots, kind and params to models.json; start with model_ctl.
3. Compare against a baseline using run, judge and report in a fresh result directory.

chat uses /v1/chat/completions; judge uses chat
through judge.py. The default judge is Qwen3.5-9B Q5_K_M with
chat_template_kwargs.enable_thinking=false. Temperature variants share ports and
weights with their base models. Stop one before starting the other.

## Interpretation

Blind judging randomizes A/B and swaps order across two rounds; only consistent
preferences count as wins. This reduces position bias but does not eliminate judge
bias or prove human-level translation quality. chrF, charBLEU, terminology retention,
length ratio and latency are supplementary. References derived from revised older
model outputs bias overlap metrics; legitimate Chinese expansions of abbreviations
can be counted as terminology losses. Compare hardware, runtime, sampling and judge
identity before comparing runs. Benchmarks do not establish document acceptance.

Each results/<run>/ directory holds results.json, judge_verdicts.json and summary.json.
See the [results archive](results/README.md), [CLI help](../README.md#model-benchmark)
and [usage guide](../docs/en/usage.md). For optional corpus regeneration with local
source caches run `.venv/bin/python -m benchmark corpus`; it changes the corpus.

`make bench-compare RUN=new-run-id` compares Hy-MT3-1.8B and Hy-MT3-7B; start the required services first. It refuses an existing run directory.
