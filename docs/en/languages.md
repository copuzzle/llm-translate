# Target languages

[简体中文](../多语言.md) | [Documentation index](../README.md)

```bash
.venv/bin/python -m booktranslate init /absolute/path/article.md --project projects/article-fr --target-language fr
.venv/bin/python -m booktranslate prepare projects/article-fr/project.json
.venv/bin/python -m booktranslate translate projects/article-fr/project.json
.venv/bin/python -m booktranslate build projects/article-fr/project.json
.venv/bin/python -m booktranslate audit projects/article-fr/project.json
.venv/bin/python -m booktranslate text '你好世界' --target-language en
```

`target_language` is a language tag, not a free-form prompt. Accepted syntax is a
2–8-letter primary subtag followed by optional 1–8-character alphanumeric subtags,
separated by hyphens. Case is normalized (pt-br → pt-BR). This validates syntax,
not membership in the IANA registry. Common tags include en, fr, de, es, ja, ko,
ar, zh-CN and zh-TW. Models receive the target name/tag in both sentence and
project requests; model availability and translation accuracy vary by language.
No live multilingual model-quality claim is made by the fake HTTP tests.

## State, caches and manual input

The default is zh-CN. Its existing directory layout and untagged historical caches
remain compatible. Every other target uses a language subdirectory beneath the
configured work, cache and output paths, e.g. work/fr, cache/fr and output/fr.
Changing target means running prepare once for that target; switching back resumes
its previous valid cache. New cache records and manifests carry target_language.
A mismatched cache language is rejected; untagged old records are treated as zh-CN.
`import-cache` skips records for another language. Existing files are not deleted.

Cache keys still fingerprint source text rather than the model. Use separate cache
roots for model/prompt comparisons. terms, reviewed, overrides and figure_notes
are explicit target-language inputs: when changing target, supply matching mappings
or clear the old ones. Manual mappings have no automatic language detection.

## Formats and limits

Unicode letters are eligible for extraction/translation, including Chinese and
Japanese sources. Protected code/links remain protected; Markdown link labels stay
unchanged. Very long indivisible segments may need smaller extraction blocks.

EPUB OPF and document lang/xml:lang record the target. EPUB and PDF HTML set text
direction for common RTL languages (ar, he, fa, ur, ps, yi, dv). PDF metadata records
the target. The zh-CN-only numbered-reference localization is disabled for other
targets. Generated labels/notices use Chinese for Chinese targets and English for
other targets; they are not translated by the model. Target-aware font fallbacks are selected for common scripts. Configure suitable fonts and
visually review shaping, bidirectional text and line breaks in your reader.
PDF/EPUB visual acceptance across languages has not been performed.

Placeholder, truncation, source and structural checks remain language-independent.
The Chinese-output heuristic runs only for Chinese targets; other languages do not
have an automatic language-quality detector. The bundled benchmark and its judge
remain English-to-Simplified-Chinese experiments, not multilingual acceptance tests.
Only chat providers are supported after removal of the native HY completion path.
