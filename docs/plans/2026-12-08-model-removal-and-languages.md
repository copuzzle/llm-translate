# Remove the legacy translator and add target-language selection

User scope: remove the obsolete model and its use/code, then support selectable
output languages. Preserve staged user work, books, historical runs and archives.

Changes: remove registry entry, dedicated launcher and native HY completion wire
path; migrate examples to Hy-MT3-7B and separate model-specific state; replace
obsolete Make targets with a guarded fresh-run comparison. Add validated target
tags to init/text/project, Unicode source eligibility, language-scoped state,
cache metadata checks, target prompts, EPUB/PDF metadata and common RTL direction.
Keep zh-CN defaults/untagged historical caches compatible. Benchmark stays EN→ZH.

Verification completed:
- Full unittest discovery passed: 16 tests; no live inference.
- Fake HTTP covers selected-target prompts, Unicode source, resume and truncation;
  migration rejection, cross-language cache/import behavior and RTL metadata checked.
- PDF rendering and Calibre invocation were stubbed: language metadata, direction,
  scoped export paths and font selection checked, not visual acceptance.
- CLI/help, shell syntax, guarded Makefile dry-run, registry scan and diff check passed.
- Local links checked in 24 current user documents: no missing targets.
- Wheel built with isolated build dependencies; extracted wheel init/prepare for fr
  passed outside the source tree. New language module present; obsolete registry
  entry and native HY provider absent. Initial no-isolation build attempt lacked
  setuptools; standard isolated build succeeded without modifying the project venv.

 No paid/live inference or multilingual
translation-quality/visual-acceptance claim. No shared weights or service processes
are deleted. Target-specific manual mappings remain explicit user configuration.
