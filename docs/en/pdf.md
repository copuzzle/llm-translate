# PDF workflow

[简体中文](../PDF流程.md) | [Documentation index](../README.md)

Text-layer PDFs are extracted per original page, translated through the shared
cache, assembled as target-language HTML and rendered with Chrome. Original figure pages
can be appended. This reflows the text; it does not reproduce the source layout.
Review columns, tables, reading order, hyphenation and sentences crossing pages.

| pdf field | Default | Meaning |
|---|---|---|
| crop | [0,0,1,1] | Normalized left/top/right/bottom; excludes blocks completely outside, does not clip intersecting blocks |
| ignore_patterns | [] | Full-block regex matches for headers/footers |
| skip_pages | [] | Explicitly reviewed 1-based source pages to omit |
| join_lines | true | Join paragraph line breaks and English hyphenation |
| text_source | unset | Separate page-keyed JSON for OCR/manual source text |
| drawing_threshold | 6 | More drawings than this marks a candidate figure page |
| headings | {} | String source page number to heading |
| figure_appendix | true | Append detected original figure pages |
| chrome | macOS Chrome path | Override the executable (or set CHROME_BIN) |

After prepare inspect `work/manifest.json` (needs_ocr, figures) and
`work/extracted-pages.json`. Figure detection is heuristic; the appendix preserves
whole source pages and does not translate text inside figures.

## Scanned pages

There is no integrated whole-book OCR. Add a reliable text layer externally or
maintain an independent UTF-8 JSON file and set pdf.text_source to its path:

```json
{"1": "Original source text from page one", "2": "Original source text from page two"}
```

Every source page needs a key. Empty pages remain needs_ocr unless explicitly
skipped. Never point text_source at the generated extracted-pages.json: prepare
rewrites that file. Run prepare after editing the independent sidecar.
Unresolved OCR pages block a full build; a preview can show the pending pages.

## Output and acceptance

build produces translated.html and translated.pdf (preview.* with --preview).
Each section identifies the original PDF page; one source page may reflow across
several output pages. Chinese fonts must be available: the HTML includes Songti SC
and Noto Serif CJK SC fallbacks. On other systems configure Chrome and inspect
font coverage before delivery; cross-platform rendering has not been accepted.

audit checks page counts against build records and extractable cover text. Render
and visually inspect representative pages separately. Source figures can remain
English. Structural success does not prove correct translation, layout or figure
coverage. The Lawson configuration is an optional data example, not a prerequisite.
