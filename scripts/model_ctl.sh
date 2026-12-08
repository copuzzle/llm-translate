#!/bin/bash
# Unified local model management: start / stop / status / mem for registry models.
# Registry: benchmark/models.json. Usage:
#   ./scripts/model_ctl.sh start <model>    # launch llama-server for a model
#   ./scripts/model_ctl.sh stop <model>     # stop by port
#   ./scripts/model_ctl.sh status           # list running translation servers
#   ./scripts/model_ctl.sh mem [models...]  # record memory (all if none given)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/.venv/bin/python"
LLAMA_HOME="${LLAMA_HOME:-$HOME/Documents/ChatGPT/llama}"
LLAMA_SERVER="${LLAMA_SERVER:-$LLAMA_HOME/runtime/llama-b13043/llama-server}"

get() { # get <model> <field>
  "$PY" -c "import json,sys;from pathlib import Path;d=json.loads((Path('$ROOT/benchmark/models.json').read_text()))['models'][sys.argv[1]];print(d.get(sys.argv[2],''))" "$1" "$2"
}
gguf() { (cd "$ROOT" && "$PY" -c "import sys;from benchmark import config;print(config.resolve_gguf(config.model(sys.argv[1])['gguf']))" "$1"); }

cmd_start() {
  local m="$1" port ctx np g
  port=$(get "$m" port); ctx=$(get "$m" context); np=$(get "$m" slots); g=$(gguf "$m")
  [[ -f "$g" ]] || { echo "GGUF not found: $g" >&2; exit 1; }
  if lsof -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then
    echo "$m already running on :$port"; exit 0
  fi
  mkdir -p "$ROOT/runtime/logs"
  echo "starting $m on :$port (ctx=$ctx slots=$np)"
  nohup "$LLAMA_SERVER" -m "$g" --host 127.0.0.1 --port "$port" -c "$ctx" -np "$np" \
    > "$ROOT/runtime/logs/$m.log" 2>&1 &
  echo "pid $!"
}

cmd_stop() {
  local port; port=$(get "$1" port)
  local pid; pid=$(lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null | head -1 || true)
  if [[ -n "$pid" ]]; then kill "$pid" && echo "stopped $1 (pid $pid, :$port)"; else echo "$1 not running"; fi
}

cmd_status() {
  for m in "$ROOT"/benchmark/models.json; do :; done
  "$PY" - "$ROOT" <<'EOF'
import subprocess, sys
sys.path.insert(0, sys.argv[1])
from benchmark import config
reg = config.models()
print(f'{"model":<20} {"port":>6}  {"status":<12} {"file_mb":>9}  {"rss_mb":>8}  {"footprint_mb":>12}')
for name, m in reg.items():
    p = m['port']
    out = subprocess.run(['lsof','-tiTCP:%d'%p,'-sTCP:LISTEN'],capture_output=True,text=True).stdout.strip()
    if not out:
        print(f'{name:<20} {p:>6}  {"down":<12}')
        continue
    pid = int(out.split()[0])
    rss = subprocess.run(['ps','-o','rss=','-p',str(pid)],capture_output=True,text=True).stdout.strip()
    foot = subprocess.run(['vmmap','-summary',str(pid)],capture_output=True,text=True).stdout
    import re
    mm = re.search(r'Physical footprint:\s+(\S+)', foot)
    gf = config.resolve_gguf(m['gguf'])
    gsz = gf.stat().st_size/1e6 if gf.exists() else 0
    print(f'{name:<20} {p:>6}  {"up":<12} {gsz:>9.0f}  {int(rss)//1024:>7}MB  {mm.group(1) if mm else "?":>12}')
EOF
}

cmd_mem() {
  local models=("$@")
  [[ ${#models[@]} -eq 0 ]] && models=($("$PY" -c "import json;from pathlib import Path;print(' '.join(json.loads(Path('$ROOT/benchmark/models.json').read_text())['models']))"))
  "$PY" -m benchmark mem "${models[@]}"
}

case "${1:-}" in
  start) cmd_start "$2" ;;
  stop)  cmd_stop "$2" ;;
  status) cmd_status ;;
  mem) shift; cmd_mem "$@" ;;
  *) echo "usage: $0 {start|stop|status|mem} [model]" >&2; exit 1 ;;
esac
