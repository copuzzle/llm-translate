# Runtime, models and provenance

[简体中文](../来源与运行环境.md) | [Documentation index](../README.md)

The verified baseline is Python 3.13 on macOS ARM64; Python 3.11+ is required.
Run make setup for Python dependencies. PDF builds require [Chrome](https://www.google.com/chrome/);
EPUB-to-PDF requires [Calibre](https://calibre-ebook.com/download). Optional figure
OCR uses macOS Swift/Vision. Cross-platform rendering and service-management tools
have not been fully validated; macOS memory measurements use vmmap.

## llama.cpp b13043

llama-b13043 is the extracted directory for the official
[ggml-org/llama.cpp b13043 release](https://github.com/ggml-org/llama.cpp/releases/tag/b13043),
not a model. Follow the [README installation commands](../../README.md#install-the-llamacpp-runtime-macos-arm64)
to download the macOS ARM64 prebuilt archive and extract it. Keep the entire
folder including dynamic libraries. Expected version: build 13043, commit 6606b17dd.
The runtime supports the completion and chat endpoints used here. Other platforms
need a matching upstream binary and an explicit LLAMA_SERVER path.

| Variable | Default / scope |
|---|---|
| LLAMA_HOME | $HOME/Documents/ChatGPT/llama; shared runtime and weights root |
| LLAMA_SERVER | $LLAMA_HOME/runtime/llama-b13043/llama-server |
| LLAMA_MODELS_DIR | $LLAMA_HOME/models; independent weight-directory override |
| MODEL_PATH | Single GGUF override for scripts/start_model.sh only |
| TRANSLATE_PORT | Port override for scripts/start_model.sh only |

A sibling ../llama directory is equivalent only in the original folder layout.
No local manifest, runtime, weights or personal filesystem paths are required
from the author's machine. Set these variables consistently in each shell.

## Download the default translation weights

Tencent publishes the [Hy-MT3-7B GGUF repository](https://huggingface.co/tencent/Hy-MT3-7B-GGUF).
Download the exact Q4_K_M filename expected by benchmark/models.json:

```bash
export LLAMA_HOME="${LLAMA_HOME:-$HOME/Documents/ChatGPT/llama}"
export LLAMA_MODELS_DIR="${LLAMA_MODELS_DIR:-$LLAMA_HOME/models}"
mkdir -p "$LLAMA_MODELS_DIR"
curl --fail --location --retry 3 --continue-at - \
  https://huggingface.co/tencent/Hy-MT3-7B-GGUF/resolve/main/Hy-MT3-7B-Q4_K_M.gguf \
  -o "$LLAMA_MODELS_DIR/Hy-MT3-7B-Q4_K_M.gguf"
shasum -a 256 "$LLAMA_MODELS_DIR/Hy-MT3-7B-Q4_K_M.gguf"
./scripts/model_ctl.sh start hy-mt3-7b
```

Review upstream license and usage terms. Record source, revision, size and SHA-256
when downloading; compare against publisher metadata for that revision. The existing
local 7B artifact is 5,145,531,232 bytes with SHA-256
e08a5098918c6615e1a84fbe714637237bfdc832e17761bdde4bb65878eb17c9.
Its original download URL was not recorded; this local hash alone does not verify
a new upstream download. No multi-gigabyte model download is part of the tests.

The optional judge uses Qwen3.5-9B-Q5_K_M.gguf from the
[Unsloth GGUF repository](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF), also available via
[ModelScope](https://modelscope.cn/models/unsloth/Qwen3.5-9B-GGUF).
The recorded ModelScope download is 6,577,841,376 bytes, SHA-256
dc2a39aef291f91a9116ad214058da0d86eb648743a124bd8c333787c4b9c91c.
Start it only for judging; it is not the production translator. Stop translators
before loading the judge when memory is limited. Experimental temperature variants
share weights and ports with base models and must not run concurrently.

## Historical data

Lawson's How Designers Think PDF and Evals for AI Engineers EPUB were imported as
optional examples. Their inputs, caches, manual revisions and outputs are local
assets, not prerequisites for a new translation. archive/, provenance/ and docs/history/
retain migration records; benchmark/results retains evidence with original model
and runtime identifiers. Historical results do not automatically describe current
performance. The shared models/runtime MANIFEST.json files, when present, describe
a local inventory and are not distributed as project dependencies.
