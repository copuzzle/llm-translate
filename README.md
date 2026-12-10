[简体中文](README.zh-CN.md) | **English**

# PDF / EPUB / Markdown Translation Workbench

A local pipeline for translating books into a chosen target language, plus a reusable benchmark for evaluating translation models. Translation is organized by **input format**: a new book is wired in through a project configuration, and every format shares the same model calls, cache, resume support and inspection entry points. The benchmark compares models on quality, latency and memory to inform model selection.

| Input | How it works | Default output |
|---|---|---|
| PDF with a text layer | Extract per page → translate → target-language typesetting → append original figure pages | HTML + PDF |
| Markdown | Protect code and links → translate text lines → assemble | Markdown |
| EPUB 2 / EPUB 3 | Discover OPF and reading order → structured extraction → translate → write back, preserving resources | EPUB, optionally converted to PDF |

Scanned PDFs are reported as pages awaiting OCR; automatic whole-book OCR is not included yet. Only unencrypted, parseable EPUBs are supported; complex layouts still require manual verification. The two existing books are examples of configuration and cache reuse — the shared pipeline does not depend on them.

## Requirements and installation

- Python 3.11+; the current baseline is Python 3.13 / macOS ARM64.
- Model runtimes and weights live in `$LLAMA_HOME` (default `$HOME/Documents/ChatGPT/llama`), not in this repository; the default runtime is llama.cpp b13043.
- PDF typesetting depends on a local Chrome; EPUB → PDF depends on Calibre; in-figure OCR assistance depends on macOS Swift / Vision.

```bash
make setup
# equivalent to:
# python3 -m venv .venv
# .venv/bin/python -m pip install -r requirements.txt
```

### Install the llama.cpp runtime (macOS ARM64)

`llama-b13043` is the local directory name for build **b13043** of [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp), not a model. Download the official prebuilt archive from the [b13043 release](https://github.com/ggml-org/llama.cpp/releases/tag/b13043); no source compilation is needed on Apple Silicon Macs. Run from this repository's root:

```bash
export LLAMA_HOME="${LLAMA_HOME:-$HOME/Documents/ChatGPT/llama}"
mkdir -p "$LLAMA_HOME/runtime"
curl --fail --location --retry 3 \
  https://github.com/ggml-org/llama.cpp/releases/download/b13043/llama-b13043-bin-macos-arm64.tar.gz \
  -o "$LLAMA_HOME/runtime/llama-b13043-bin-macos-arm64.tar.gz"
tar -xzf "$LLAMA_HOME/runtime/llama-b13043-bin-macos-arm64.tar.gz" \
  -C "$LLAMA_HOME/runtime"
"$LLAMA_HOME/runtime/llama-b13043/llama-server" --version
```

The version output should include build `13043` and commit `6606b17dd`. Keep the whole extracted directory, including its `.dylib` libraries. The launcher defaults to this `llama-server`; for another location, set `LLAMA_SERVER` to the executable's absolute path. This archive contains the inference runtime only; obtain the GGUF weights separately and place them in `$LLAMA_HOME/models/` (or set `LLAMA_MODELS_DIR`) before starting a model. This archive is specific to macOS ARM64; other platforms need a matching upstream build and an explicit `LLAMA_SERVER` path.

## Quick start

Download the GGUF weights using [Runtime and models](docs/en/runtime.md#download-the-default-translation-weights), then start the default book-translation model Hy-MT3-7B (`:18266`):

```bash
./scripts/model_ctl.sh start hy-mt3-7b
```

In another terminal:

```bash
.venv/bin/python -m booktranslate init '/absolute/path/book.epub' --project projects/my-book --title 'Book Title · Simplified Chinese Translation'
.venv/bin/python -m booktranslate prepare projects/my-book/project.json
.venv/bin/python -m booktranslate status projects/my-book/project.json
.venv/bin/python -m booktranslate translate projects/my-book/project.json --limit 3
.venv/bin/python -m booktranslate build projects/my-book/project.json --preview
.venv/bin/python -m booktranslate audit projects/my-book/project.json --preview
```

PDF usage is identical; `init` detects the format automatically. Drop `--limit` to translate the remaining content, and drop `--preview` to build the full translation. PDF builds need Chrome; EPUB → PDF uses Calibre via `python -m booktranslate export-pdf` or `scripts/epub_pdf.sh`.

## Model management

`benchmark/models.json` is the single model registry (label / gguf / port / context / slots / kind / params). `scripts/model_ctl.sh` starts and stops services from that registry, so llama-server arguments no longer need to be assembled by hand:

```bash
./scripts/model_ctl.sh start <key>     # start
./scripts/model_ctl.sh stop <key>      # stop by port
./scripts/model_ctl.sh status          # ports, file sizes, RSS/footprint
./scripts/model_ctl.sh mem [<key>...]  # record memory usage
make model-up MODEL=hy-mt3-7b          # start just one (Makefile equivalent)
```

| key | Role | Request shape | Port |
|---|---|---|---|
| `hy-mt3-7b` | Default book-translation model | `chat` | 18266 |
| `hy-mt3-1.8b` | Same-size comparison | `chat` | 18268 |
| `qwen3.5-9b-judge` | Blind judge (default) | `judge` / chat | 18267 |

`hy-mt3-7b-t015` and `hy-mt3-1.8b-t015` are experimental variants with temperature=0.15; they share weights and ports with their base models and cannot run alongside them.

⚠️ Start only the services you need. Keeping several large models resident at once on an M2 Pro / 32GB exhausts Metal memory; inference then fails with `Compute error` (`Insufficient Memory` in the logs), which is easily mistaken for a corrupted model. Check available memory before running `make model-up` to start every model.

By default, weights are stored under `$LLAMA_HOME/models/` (`$HOME/Documents/ChatGPT/llama/models`) (upstream filenames; a local `MANIFEST.json` may record inventory), and runtimes under `$LLAMA_HOME/runtime/llama-b13043/`. Paths can be overridden with `LLAMA_HOME`, `LLAMA_SERVER` and `LLAMA_MODELS_DIR`; see [Sources and runtime environment](docs/en/runtime.md).

## Model benchmark

The corpus is fixed at 40 technical English paragraphs (16 short / 16 medium / 8 long, with human references). Blind judging is the primary criterion: a neutral judge receives A/B in random order over two rounds with the order swapped, and only consistently preferred wins across both rounds are counted. chrF / charBLEU / terminology retention are recorded for reference only — the reference translations come from revised outputs of an older model, so those metrics carry a systematic bias.

```bash
./scripts/model_ctl.sh start hy-mt3-1.8b
./scripts/model_ctl.sh start hy-mt3-7b

.venv/bin/python -m benchmark run hy-mt3-1.8b hy-mt3-7b \
  --out benchmark/results/my-run/results.json
./scripts/model_ctl.sh stop hy-mt3-1.8b
./scripts/model_ctl.sh stop hy-mt3-7b
./scripts/model_ctl.sh start qwen3.5-9b-judge
.venv/bin/python -m benchmark judge hy-mt3-1.8b hy-mt3-7b \
  --results benchmark/results/my-run/results.json
.venv/bin/python -m benchmark report benchmark/results/my-run/results.json
```

For the full workflow, adding new models and overriding parameters, see the [benchmark workbench](benchmark/README.md); for earlier conclusions see the [results archive](benchmark/results/README.md).

Current translation service:

- Translation uses Hy-MT3-7B chat by default; only OpenAI-compatible chat services are supported.

## Documentation

English and Chinese guides are listed in the [documentation index](docs/README.md). Choose a target language with `--target-language` (default `zh-CN`).

- [Usage guide](docs/en/usage.md): consolidated commands, project configuration, cache and troubleshooting.
- [PDF pipeline](docs/en/pdf.md): text extraction, scanned pages, figures and pagination.
- [Markdown pipeline](docs/en/markdown.md): conservative text translation with protected code and links.
- [EPUB pipeline](docs/en/epub.md): OPF, navigation, code/formula/link protection and structural checks.
- [Architecture and quality control](docs/en/quality.md): shared modules, format adapters, tests and limitations.
- [Sources and migration history](docs/en/runtime.md): origin of the two earlier efforts, runtime environment and weight inventory.
- [Example projects](examples/README.md): how the two imported books are reused as format examples.
- [Model benchmark](benchmark/README.md): reusable iterative evaluation of translation models; [results archive](benchmark/results/README.md).

## Project layout

```text
booktranslate/        Core package: configuration, cache, model requests, resume
  formats/            PDF / EPUB format adapters (prepare/build/audit)
benchmark/            Model benchmark workbench: corpus, runner, metrics, blind judge, memory measurement
  models.json         Model registry (new models are added only here)
  corpus/             Fixed evaluation corpus (with human references)
  results/            Historical results + memory data (archived in Git)
runtime/              Local runtime records (pip-freeze) and service logs (not in Git)
templates/            Reusable default PDF / EPUB configuration
projects/             New book projects, created by you, not in Git by default
examples/             Existing book configurations for both formats
books/                Imported book data, manual revisions and past deliverables
scripts/
  model_ctl.sh        Unified model service management (start/stop/status/mem)
  start_qwen35_chat.sh Historical script: Qwen3.5 Q4 download and launch
  epub_pdf.sh         EPUB → PDF (Calibre)
  status.py           Batch status of the example projects
archive/              Original scripts and replaced one-off scripts, kept for provenance
provenance/           Source records, migration inventory and verification notes
tests/                Pipeline integration tests, independent of any book title
docs/history/         Older organizing documents, not current entry points
pyproject.toml        Package metadata, dependencies and command entry points
Makefile              Common tasks (setup/test/model-*/bench-*)
```

## Verification and backup

```bash
make test
# equivalent to: .venv/bin/python -m unittest discover -s tests -v
```

Tests use temporary PDF/EPUB/Markdown files and a local fake model service; no real model is called. Large inputs, caches, outputs, binaries and `.venv` are ignored by Git; a backup must additionally include inputs, project configuration, cache, manual revisions, work and output, and offline operation also requires the model weights and runtime directories.

Model weights are not stored in this repository. They live in `$LLAMA_HOME/models/` by default (a local `MANIFEST.json`, if present, records inventory and sources); this repository records official file names only, and the whole weight directory can be relocated with `LLAMA_MODELS_DIR`.

## Agent development and reuse

Start with [AGENTS.md](AGENTS.md) for the development entry points, [architecture](docs/architecture.md) for module responsibilities, and the [translation spec](docs/specs/translation.md) for behavioural contracts. Other agents can load the [booktranslate skill](skills/booktranslate/SKILL.md) and call the installed CLI. `model.kind: "chat"` can point at an OpenAI-compatible service by setting both `url` and `name`; the default is chat / hy-mt3-7b, only chat services are supported. `TRANSLATE_WORKERS` controls parallelism within a single command. Each model uses its own cache; concurrent multi-process writes to the same project are not supported.

## Choose the output language

```bash
.venv/bin/python -m booktranslate init /absolute/path/book.epub --project projects/book-fr --target-language fr
.venv/bin/python -m booktranslate text '你好，世界！' --target-language en
```

Set `target_language` in project.json for an existing project. Use language tags
such as en, fr, de, es, ja, ko, ar, zh-CN or zh-TW; actual language quality depends
on the configured model. The default remains zh-CN. Non-default targets use
language subdirectories under work/cache/output, so changing the target does not
silently reuse another language's translations. Run prepare for each new target;
provide terminology and manual revisions in that target language. See the
[language guide](docs/en/languages.md) for cache compatibility and limitations.

## Translating a Markdown file

Start the model service from your configuration, then run (supports `.md` and `.markdown`):

```bash
python -m booktranslate init /absolute/path/article.md --project projects/article
python -m booktranslate prepare projects/article/project.json
TRANSLATE_WORKERS=4 python -m booktranslate translate projects/article/project.json
python -m booktranslate build projects/article/project.json
python -m booktranslate audit projects/article/project.json
```

The translation is written to `projects/article/output/translated.md`. Edit `model` in the project JSON to choose a service; re-running translate resumes from where it stopped. The source file stays in place. Markdown uses a conservative line-by-line mode that preserves code fences, indented code, leading YAML, inline code, whole links (including labels), HTML tags and URLs. Headings and list prefixes are preserved; complex nesting, tables, HTML blocks and math have no complete syntax-level guarantee and need manual review. Newlines introduced by the model block the build.

## Translating a single sentence

No project needed (start the corresponding model service first):

```bash
.venv/bin/python -m booktranslate text "Hello, world!"
# OpenAI-compatible chat service
.venv/bin/python -m booktranslate text "How does this work?" --kind chat --url http://127.0.0.1:18266/v1/chat/completions --model hy-mt3-7b
# JSON output for agents
.venv/bin/python -m booktranslate text "Hello!" --json
```

Stdout contains only the translation in the selected language (default zh-CN); `--json` prints `{"translation":"…"}`. `--timeout` (seconds), `TRANSLATE_URL` and the existing credential environment variables are supported; no cache or project files are created.

## Recognize text in one image on macOS

From the repository root, run the script with macOS Swift and Vision. It recognizes Simplified Chinese and English locally.

```bash
./scripts/ocr_image.swift "/path/to/image.png"
./scripts/ocr_image.swift "/path/to/image.png" --json
./scripts/ocr_image.swift "/path/to/image.png" --output result.json
```

The default prints plain text. JSON contains a `lines` array, which is empty when Vision finds no text. `--output` writes to a new file and rejects existing paths.
