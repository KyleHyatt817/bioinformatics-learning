#!/usr/bin/env bash
set -euo pipefail

make build
make test
make run-stub

latest_manifest=$(ls -1t outputs/*/manifest.json | head -n 1)
if [[ ! -f "${latest_manifest}" ]]; then
  echo "manifest.json not found after stub run"
  exit 1
fi

python3 - <<'PY'
import json
import sys
from pathlib import Path

manifest_path = Path(sys.argv[1])
with manifest_path.open() as handle:
    payload = json.load(handle)
if "run_id" not in payload:
    raise SystemExit("manifest.json missing run_id")
PY
"${latest_manifest}"
