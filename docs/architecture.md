# Module structure

CLI → project / translation / formats; translation → providers / project;
formats → project / rendering. Benchmark remains an independent experiment package.
`core.py` is a compatibility interface for existing callers.

| Directory/module | Responsibility |
|---|---|
| booktranslate/project.py | Configuration, identity, manifests, cache and validation |
| booktranslate/translation.py | Deduplication, bounded threads, retries, chunking, resume |
| booktranslate/providers.py | OpenAI-compatible chat HTTP adapter |
| booktranslate/formats/ | PDF/EPUB/Markdown prepare, build and structural audit |
| booktranslate/languages.py | Language tags, prompt names, direction and font fallbacks |
| booktranslate/rendering.py | Chrome PDF rendering |
| benchmark/ | Registry, corpus, runner, metrics, blind judge, reports, memory |
| benchmark/results/ | Versioned experimental evidence |
| runtime/ | Ignored local service logs and environment records |
| skills/booktranslate/ | Agent invocation instructions |
| docs/specs/ | Behavior contracts |
| docs/plans/ | Implementation and verification records |

Model configuration is explicit per project; benchmark registry settings do not
silently change production defaults. Old cache identities remain source based.
Use a fresh cache directory when changing model or prompt to compare results;
current caches do not fingerprint the model. Concurrent processes must not write
the same project/cache; parallelism is supported within one translate invocation.

`formats/markdown.py` implements conservative UTF-8 Markdown extraction,
protected line assembly and audit through the same format interface.

Non-default target languages namespace work/cache/output; manifests and cache
records carry target_language. Untagged historical state is treated as zh-CN.
