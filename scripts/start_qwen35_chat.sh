#!/bin/bash
# 历史脚本：下载 Qwen3.5-9B Q4_K_M 并启动 llama-server。
# 现在共享库已有 Q5_K_M，日常请用 ./scripts/model_ctl.sh start qwen3.5-9b-judge。
# 保留此脚本仅用于重新下载 Q4 或断点续传。
set -uo pipefail

LLAMA_HOME="${LLAMA_HOME:-$HOME/Documents/ChatGPT/llama}"
MODEL="$LLAMA_HOME/models/Qwen3.5-9B-Q4_K_M.gguf"
URL="https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/resolve/main/Qwen3.5-9B-Q4_K_M.gguf"
EXPECTED=5680522464          # 字节数，用于判断下载完成
PORT="${CHAT_PORT:-18270}"
CTX="${CHAT_CTX:-32768}"
SERVER="${LLAMA_SERVER:-$LLAMA_HOME/runtime/llama-b13043/llama-server}"

mkdir -p "$(dirname "$MODEL")"

size() { stat -f%z "$MODEL" 2>/dev/null || echo 0; }

until [ -f "$MODEL" ] && [ "$(size)" -ge "$EXPECTED" ]; do
  echo "[$(date '+%H:%M:%S')] downloading… $(du -h "$MODEL" 2>/dev/null | cut -f1)"
  curl -L --fail -C - \
       --retry 5 --retry-delay 5 --retry-all-errors \
       --connect-timeout 30 \
       --speed-limit 1024 --speed-time 120 \
       -o "$MODEL" "$URL" || true
  sleep 5
done

echo "[$(date '+%H:%M:%S')] model ready: $(du -h "$MODEL" | cut -f1), starting server on port $PORT"
exec "$SERVER" -m "$MODEL" \
  --host 127.0.0.1 --port "$PORT" \
  -c "$CTX" --jinja -np 1
