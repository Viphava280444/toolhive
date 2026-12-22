#!/bin/bash
# Real backends, the real "thv vmcp serve" and the real client SDKs for Python and TypeScript.
# Usage: THV=<thv binary> run.sh [work folder]   The work folder keeps the SDKs and the logs. Default: a new temporary one.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
work="${1:-$(mktemp -d)}"; mkdir -p "$work/node"; work="$(cd "$work" && pwd)"
environment() { # <folder> <package>
  [ -x "$work/$1/bin/python" ] && return
  if command -v uv >/dev/null; then
    uv venv -q --python 3.12 "$work/$1" && uv pip install -q --python "$work/$1/bin/python" "$2"
  else
    python3 -m venv "$work/$1" && "$work/$1/bin/pip" install -q "$2"
  fi
}
environment sdk1 'mcp==1.30.0'
environment sdk2 'mcp==2.4.0'
cp "$here/client.mjs" "$work/node/"
if [ ! -d "$work/node/node_modules/@modelcontextprotocol/client" ]; then
  echo '{"private":true,"type":"module"}' > "$work/node/package.json"
  npm install --prefix "$work/node" --silent --no-audit --no-fund @modelcontextprotocol/client@2.6.0
fi
mkdir -p "$work/run"
"$work/sdk2/bin/python" "$here/check.py" "$THV" "$work/sdk1/bin/python" "$work/sdk2/bin/python" "$work/node" "$work/run"
