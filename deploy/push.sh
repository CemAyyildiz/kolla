#!/usr/bin/env bash
# Runs ON YOUR MACHINE: copies the working tree to the server and (re)starts the stack.
# Usage: deploy/push.sh root@SERVER_IP
set -euo pipefail
target="${1:?usage: deploy/push.sh user@host}"
cd "$(dirname "$0")/.."

rsync -az --delete \
  --exclude .git --exclude node_modules --exclude .venv --exclude dist --exclude data \
  --exclude '*.db' --exclude '*.pt' --exclude .env --exclude __pycache__ \
  --exclude .pytest_cache --exclude .ruff_cache \
  ./ "$target:/opt/nobetci/"
ssh "$target" 'bash /opt/nobetci/deploy/bootstrap.sh'
