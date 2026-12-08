# EPUB workflow

[简体中文](../EPUB流程.md) | [Documentation index](../README.md)

Supports parseable, unencrypted EPUB 2/3. Discovery reads META-INF/container.xml,
then OPF manifest and spine, NCX and EPUB 3 nav without assuming fixed filenames
or an OPF at the archive root. Translation tasks include leaf blocks, mixed direct
text, navigation/link labels and optional natural-language code notes.

Code, math, SVG, links, footnote superscripts and translate="no" content are
protected using ZXQ000QXZ-style placeholders. Counts are checked before restoring
markup. Link labels are translated separately; URLs and anchors stay intact.
Ordinary inline emphasis may be flattened during block replacement.

| epub field | Default | Meaning |
|---|---|---|
| preserve_documents | [] | Regexes over package paths; preserve matching document bodies (titles can still translate) |
| localize_references | true | Chinese labels for numbered references (only when target is zh-CN; otherwise preserved) |
| example_notes | false | Target-language reading notes for natural-language strings/comments in code examples |

figure_notes maps image filenames to Target-language translator notes without replacing
images. Check ambiguity when filenames repeat. These are translator additions,
not original text. Optional macOS-only OCR:

```bash
swift scripts/ocr.swift /absolute/path/png-directory > figure-ocr.json
```

This recognizes English in PNGs; it does not translate or edit the image. Review
the OCR and enter Target-language explanations in figure_notes before building.

build updates OPF title/language, NCX/nav and adds Reading CSS and a machine-assisted
translation notice. It preserves the spine and asset paths. mimetype is first in
the ZIP and uncompressed. Missing translations permit only a preview build.

audit compares pre/code/math/svg counts and text, original anchors, remaining
placeholders, internal links and image targets, image/SVG/font bytes, and writes
numeric-review.json for human review. A numeric difference can be legitimate;
matching numbers do not establish correct meaning. Audit is not EPUBCheck and
does not cover DRM, every media overlay/script feature or all resource semantics.

Use export-pdf for optional Calibre conversion after building. Inspect long tables,
code wrapping, footnotes and formulas separately: an EPUB audit does not validate
PDF layout. Calibre defaults use macOS Chinese fonts; on another platform use
installed equivalent fonts with ebook-convert directly if necessary.
