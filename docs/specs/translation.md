# Translation contract

## CLI

`booktranslate init SOURCE --project DIR` creates config-relative paths.
`prepare CONFIG` extracts tasks; `translate CONFIG [--limit N]` processes missing
unique tasks; `status CONFIG` reports readiness; `build CONFIG [--preview]` and
`audit CONFIG [--preview]` assemble and check outputs. Existing `python -m
booktranslate` and `mt-benchmark` entry points remain supported.

Successful commands emit a JSON result to stdout; translation progress goes to
stderr. Failure returns 2; argument parsing also uses argparse exit codes.
A limited translation may succeed with remaining tasks; full translation requires
complete status. Status reports incompleteness without treating it as an error.

## Providers and parallelism

`model.kind` is `completion` (default HY prompt) or `chat` (OpenAI-compatible).
Set `url`, `name` (chat model), `max_tokens`, `temperature`, `top_p`, `timeout`,
`retries`, `chunk_chars`, `workers`. Environment `TRANSLATE_URL` and
`TRANSLATE_WORKERS` override config. API keys come from `TRANSLATE_API_KEY` or
the environment variable named in `api_key_env`, never committed configuration.
Only Simplified Chinese output is currently supported.

Workers default to 4, must be positive, and deduplicate source keys. Successful
segments are persisted individually; failed tasks appear in
`work/translation-errors.json`. Re-running resumes from valid cache.
Placeholder multiplicity must match. Truncated responses cannot enter the cache.
The Chinese-output heuristic and structural checks do not prove semantic quality.

## Formats and safety

Source checksum and extraction settings must match the prepared manifest.
Scanned pages require OCR; full build must reject unresolved OCR/missing tasks.
EPUB preserves protected markup and audits internal links. Rendering needs local
Chrome or Calibre as described in the format guides.

## Acceptance checks

Fake HTTP tests cover resume, failure, completion/chat request shapes and
truncation. Generated PDF/EPUB fixtures cover extraction and protected content.
Installed-package validation checks templates and benchmark data are bundled.

## Markdown

`init` accepts `.md` and `.markdown`, normalized to format `markdown`.
UTF-8 input is extracted line by line. Fenced/indented code, leading YAML front
matter, reference definitions and blank/separator lines are copied. Inline code,
whole inline links/images, HTML tags and URLs are placeholders; headings/list
prefixes and original line endings are assembled separately. Link labels remain
untranslated. Full CommonMark/GFM parsing, HTML blocks and math are not supported.
Build rejects missing translations and introduced newlines. Preview retains
untranslated lines. Output is translated.md (preview.md for preview). Audit
compares the file with protected assembly; it does not assess semantic quality.

## Sentence command

`text TEXT [--kind completion|chat] [--url URL] [--model NAME]
[--timeout SECONDS] [--json]` translates directly to Simplified Chinese without
project files/cache. Default stdout is plain translation; --json emits an object
with translation. Empty input, invalid timeout, HTTP/provider errors, truncation
and invalid placeholder output return 2 with stderr diagnostics and no stdout.
Existing environment URL/credential behavior applies. One request, no retries.

Default update: new projects and `text` use chat / hy-mt3-7b at
http://127.0.0.1:18266/v1/chat/completions (temperature 0.7, top_p 0.6).
Explicit kind always wins. Legacy projects without kind whose configured URL
ends in /completion retain completion protocol. Existing caches are unchanged.

## Documentation and local runtime paths

Current user documentation has English and Simplified Chinese entry points at
docs/README.md and docs/README.zh-CN.md. UI/help language does not change the
translation target: only zh-CN output is implemented.

The model launcher uses LLAMA_SERVER or LLAMA_HOME/runtime/llama-b13043/llama-server.
Registry weights resolve via LLAMA_MODELS_DIR, then LLAMA_HOME/models, then the
existing default $HOME/Documents/ChatGPT/llama/models. Absolute GGUF paths remain
absolute. The launcher creates runtime/logs on first start. No live or paid model
calls are required by the test suite.
