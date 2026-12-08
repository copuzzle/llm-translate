[简体中文](README.zh-CN.md) | **English**

# Format examples

These configurations demonstrate book-specific data outside the shared implementation.
Use templates/pdf.json, templates/epub.json or templates/markdown.json for a new
project. A fresh clone does not contain the copyrighted source books and local
caches: use your own input with init rather than expecting these examples to run.

| Configuration | Format | Demonstrates |
|---|---|---|
| lawson.json | PDF | Page text sidecar, headings and historical page-cache import |
| evals.json | EPUB | Terms, manual revisions, preserved references, figure/code notes |

With the corresponding local books/ assets available:

```bash
.venv/bin/python -m booktranslate prepare examples/lawson.json
.venv/bin/python -m booktranslate import-cache examples/lawson.json --from books/lawson/work
.venv/bin/python -m booktranslate status examples/lawson.json
.venv/bin/python -m booktranslate prepare examples/evals.json
.venv/bin/python -m booktranslate import-cache examples/evals.json --from books/evals
.venv/bin/python -m booktranslate build examples/evals.json --preview
.venv/bin/python -m booktranslate audit examples/evals.json --preview
```

New work/cache/output live in each book's workflow/ directory. Cache import matches
exact source text, never page number alone. Broader EPUB extraction can change task
counts. Reviewed/overrides are explicit data. Archived scripts and old deliverables
remain snapshots; use status for current progress and review new output independently.
