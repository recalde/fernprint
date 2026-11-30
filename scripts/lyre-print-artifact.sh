#!/usr/bin/env bash
# Silver-path bridge: print a FernPrint render PNG on Lyre via ThermalPrinterX3.
# Requires: ssh host "living-room", paired ORGBRO X3, ~/ThermalPrinterX3 on Lyre.
set -euo pipefail

API_BASE="${FERNPRINT_API:-http://127.0.0.1:8050/api/v1}"
LYRE_HOST="${LYRE_SSH:-living-room}"
X3_REPO="${LYRE_X3_DIR:-~/ThermalPrinterX3}"
MAC="${X3_MAC:-}"

usage() {
  cat <<'EOF'
Usage:
  lyre-print-artifact.sh <artifact-id>              # fetch preview.png from API, print on Lyre
  lyre-print-artifact.sh --file <local.png>         # copy local PNG to Lyre and print
  lyre-print-artifact.sh --job <print-job-uuid>     # resolve preview_url from job list (best-effort)

Env: FERNPRINT_API, LYRE_SSH, LYRE_X3_DIR, X3_MAC (skip auto-detect when set)
EOF
}

artifact_id=""
local_file=""
job_id=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --file) local_file="${2:?}"; shift 2 ;;
    --job) job_id="${2:?}"; shift 2 ;;
    *) artifact_id="$1"; shift ;;
  esac
done

tmp="$(mktemp -t fernprint-artifact.XXXXXX.png)"
trap 'rm -f "$tmp"' EXIT

if [[ -n "$local_file" ]]; then
  cp "$local_file" "$tmp"
elif [[ -n "$job_id" ]]; then
  preview="$(curl -fsS "${API_BASE}/print-jobs" | python3 -c "
import json, sys
job_id = sys.argv[1]
for j in json.load(sys.stdin):
    if j.get('id') == job_id:
        u = j.get('preview_url') or ''
        print(u.split('/artifacts/')[-1].replace('/preview.png','') if u else '')
        break
" "$job_id")"
  [[ -n "$preview" ]] || { echo "Job $job_id has no preview artifact" >&2; exit 1; }
  artifact_id="$preview"
fi

if [[ -n "$artifact_id" && -z "$local_file" ]]; then
  curl -fsS "${API_BASE}/artifacts/${artifact_id}/preview.png" -o "$tmp"
fi

if [[ ! -s "$tmp" ]]; then
  usage >&2
  exit 1
fi

remote="/tmp/fernprint-${artifact_id:-print}.png"
scp -q "$tmp" "${LYRE_HOST}:${remote}"

mac_args=()
if [[ -n "$MAC" ]]; then
  mac_args=(--mac "$MAC")
fi

ssh "$LYRE_HOST" "cd ${X3_REPO} && python3 x3print.py image '${remote}' ${mac_args[*]:+${mac_args[*]}}"