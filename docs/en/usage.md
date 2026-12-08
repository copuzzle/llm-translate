# Usage guide

[简体中文](../使用文档.md) | [Documentation index](../README.md)

Run commands from the repository root. `python` below means `.venv/bin/python`.
Install with `make setup` (Python 3.11+). The verified baseline is Python 3.13 on
macOS ARM64. See [runtime and models](runtime.md) before starting local inference.
Choose the target with `init --target-language fr` or `text --target-language ja`;
existing projects use `target_language` in project.json. The default remains zh-CN.
The supplied benchmark corpus is specifically English-to-Chinese.

```bash
./scripts/model_ctl.sh start hy-mt3-7b
curl --fail http://127.0.0.1:18266/health
.venv/bin/python -m booktranslate init /absolute/path/book.epub --project projects/book --title 'Book · Simplified Chinese Translation'
.venv/bin/python -m booktranslate prepare projects/book/project.json
.venv/bin/python -m booktranslate status projects/book/project.json
.venv/bin/python -m booktranslate translate projects/book/project.json --limit 3
.venv/bin/python -m booktranslate build projects/book/project.json --preview
.venv/bin/python -m booktranslate audit projects/book/project.json --preview
```

Review sample meaning and layout, then run translate without `--limit` and build /
audit without `--preview`. The same commands accept `.pdf`, `.epub`, `.md` and
`.markdown`. Input files stay in place. Relative configuration paths are resolved
against project.json, not the shell directory. `init` refuses to overwrite a project.
Preview files may contain untranslated source; do not deliver them as complete translations.

## Configuration

Templates live in `templates/` and the installed package. Main fields:

| Field | Meaning |
|---|---|
| format / source / title | Format, input path and output title |
| target_language | Target language tag, e.g. en, fr, ja, ar or zh-CN (default) |
| work / cache / output | Intermediate records, translation cache and deliverables |
| terms | Source-to-target dictionary or JSON dictionary path |
| overrides | Source-to-reviewed-translation dictionary, JSON or tab-separated TSV path |
| reviewed | Source-hash-to-reviewed-translation dictionary or JSON path |
| figure_notes | EPUB image filename to Target-language translator note, dictionary or JSON path |
| model | kind, url, name, workers, timeout, retries, chunk_chars and sampling parameters |
| pdf / epub | Format settings; see the individual guides |

New projects and `text` use `chat` / `hy-mt3-7b` at
`http://127.0.0.1:18266/v1/chat/completions`, temperature 0.7, top_p 0.6.
Only chat requests are supported. For another
OpenAI-compatible service set kind=chat, url and name together. Supply credentials
through `TRANSLATE_API_KEY` or the environment variable named by `model.api_key_env`.
Never store keys in project JSON or logs.

`TRANSLATE_URL` overrides the URL; `TRANSLATE_WORKERS` overrides workers (default 4).
`CHROME_BIN` or `pdf.chrome` selects Chrome; `CALIBRE_BIN` selects ebook-convert.
See [runtime paths](runtime.md) for launcher variables.

## Resume and review

Cache filenames use the first 24 SHA-256 characters of the source text. Each JSON
stores source, translation and target_language. Source identity and protected placeholder counts
are checked. Precedence is reviewed → overrides → cache. Terms affect new requests,
not existing translations. Use a fresh project or cache when changing model or
prompt: cache identities do not fingerprint the model. Never run multiple writers
against one project/cache. One translate invocation supports bounded parallelism.

Failures appear in `work/translation-errors.json`; fix the cause and repeat translate.
The manifest binds the source checksum and extraction settings. After changing
extraction settings or a PDF text sidecar run prepare again. For a changed book
edition create a separate project. Import historical caches only by exact source:

```bash
.venv/bin/python -m booktranslate import-cache projects/book/project.json --from /absolute/path/old-cache
```

Successful project commands emit JSON; progress is on stderr. Failure returns 2.
A limited translate can succeed with work remaining; an unlimited translate returns
2 if incomplete. status reports missing tasks normally, but invalid caches fail.
Full builds reject missing or corrupt translations. Preview permits missing tasks,
but not corrupt caches. Numeric differences form a review queue, not a semantic verdict.

```bash
.venv/bin/python -m booktranslate export-pdf projects/book/project.json --preview
.venv/bin/python -m booktranslate text 'Hello, world!' --json
```

`export-pdf` converts an already built EPUB using Calibre. `text` creates no project
or cache; it prints plain translation by default and a translation object with
`--json`. Use `--kind`, `--url`, `--model` and `--timeout` for an explicit endpoint.

## Troubleshooting and backup

- Connection refused: check `/health`, port and protocol; use the configured chat endpoint.
- Protected placeholder mismatch: preserve every placeholder exactly once as required by source multiplicity; retry or provide a reviewed translation.
- Truncated response: reduce chunk_chars or adjust context/max_tokens.
- Oversized indivisible segment: split at extraction; do not cut protected tokens arbitrarily.
- Stale locator or extraction settings: run prepare again and rebuild.
- Scanned PDF: provide an OCR text sidecar or explicitly reviewed skipped pages.
- EPUB parse failure: check encryption and XHTML validity; malformed files are not automatically repaired.

Check covers, navigation, long tables, code, formulas, footnotes, figures and page
breaks in a reader. Structural audit does not establish translation accuracy or
visual quality. Back up inputs, configuration, caches, manual revisions, work and
output. Offline operation also requires weights and the complete runtime directory;
a Git clone alone does not contain these local assets or the example books.

## Migrating an older project

The native HY completion provider and its launcher have been removed. Set model.kind
to chat, model.url to http://127.0.0.1:18266/v1/chat/completions, model.name to
hy-mt3-7b, temperature to 0.7 and top_p to 0.6. Start that model with model_ctl.sh.
Use a new cache directory to avoid silently mixing model outputs. Existing source
files, human revisions and historical caches are not deleted or rewritten.
