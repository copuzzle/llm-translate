# Markdown workflow

[简体中文](../Markdown流程.md) | [Documentation index](../README.md)

Use the same init / prepare / translate / build / audit commands as for books,
with a UTF-8 .md or .markdown source. Output is output/translated.md, or preview.md
with --preview. The source remains untouched; rerunning translate resumes.

The adapter uses conservative line processing. Fenced and indented code, leading
YAML front matter, reference definitions and blank/separator lines are copied.
Inline code, whole links/images (including labels), HTML tags and URLs are protected.
Heading/list prefixes and original line endings are assembled separately. Unlike
EPUB, Markdown link labels remain untranslated.

Full CommonMark/GFM parsing is not implemented. Review complex nesting, tables,
HTML blocks and math manually. A model-introduced newline blocks build. Full build
rejects missing translations; preview retains untranslated source. Audit compares
the output against protected assembly and does not evaluate semantic accuracy.
