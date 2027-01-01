#!/usr/bin/env bash
# Start the pass-through proxy on the Docker bridge address, so that only local containers reach it.
# Use: OPENROUTER_API_KEY=<key> MODEL_PROXY_KEY=<any random string> bash reproduce/neon_proxy/start.sh [limit in USD]
# The process refuses further calls when its bill reaches the limit (default 14.5).
set -euo pipefail
: "${OPENROUTER_API_KEY:?set OPENROUTER_API_KEY}" "${MODEL_PROXY_KEY:?set MODEL_PROXY_KEY}"
export PROXY_MAX_USD=${1:-14.5}
exec python3 "$(dirname "$0")/passthrough2.py"
