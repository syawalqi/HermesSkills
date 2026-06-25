#!/bin/bash
# Source the global .env to get correct API keys
set -a
source /root/.hermes/.env
set +a
echo "OPENCODE_GO_API_KEY set: ${OPENCODE_GO_API_KEY:0:15}..."
hermes -p initiator chat -q "Say just hello and nothing else"
