# International user documentation and onboarding

Scope: English and Chinese current documentation, runtime/weight acquisition,
accurate defaults, and portable path configuration. Translation output remains
Simplified Chinese. Historical books, archived source records, benchmark runs,
and legacy registry entries remain intact for reproducibility.

Plan:
1. Provide English guides and language links for all current user workflows.
2. Correct outdated defaults, module ownership, setup and model instructions.
3. Make LLAMA_HOME consistently locate weights and ensure fresh service logs exist.
4. Validate local links, shell syntax, CLI help and the complete offline test suite.

Verification completed:
- Full unittest discovery passed (see local /tmp/translate-international-tests.log).
- booktranslate and benchmark CLI help passed.
- 22 current documentation files checked: no missing local link targets.
- bash -n passed for model_ctl.sh, start_model.sh and epub_pdf.sh; git diff --check passed.
- Regression coverage verifies LLAMA_HOME, LLAMA_MODELS_DIR precedence and absolute GGUF paths.
- A fresh temporary launcher tree with custom LLAMA_HOME and a stub executable created runtime/logs successfully; no inference service was used.
- Tencent Hugging Face model API confirmed the Hy-MT3-7B Q4_K_M filename. The official b13043 release/archive was checked in the preceding README update.

No live translation, paid calls, multi-GB weight downloads or new benchmark run.
No new translation-accuracy or cross-platform visual-acceptance claim. Chinese
output notices are intentional target-document content, not untranslated CLI help.
Historical evidence and registry compatibility entries remain preserved.
