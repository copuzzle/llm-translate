#!/bin/bash
set -euo pipefail
LLAMA_HOME="${LLAMA_HOME:-$HOME/Documents/ChatGPT/llama}"
MODEL_PATH="${MODEL_PATH:-${LLAMA_MODELS_DIR:-$LLAMA_HOME/models}/HY-MT1.5-1.8B-Q4_K_M.gguf}"
LLAMA_SERVER="${LLAMA_SERVER:-$LLAMA_HOME/runtime/llama-b13043/llama-server}"
[[ -f "$MODEL_PATH" ]] || { echo "Set MODEL_PATH (or LLAMA_MODELS_DIR) to the HY-MT1.5-1.8B GGUF file" >&2; exit 1; }
exec "$LLAMA_SERVER" -m "$MODEL_PATH" --host 127.0.0.1 --port "${TRANSLATE_PORT:-18265}" -c 40960 -np 10
