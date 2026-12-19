#!/usr/bin/env bash
# Runs ON THE SERVER, from the project directory. Safe to run again after every update.
set -euo pipefail
cd "$(dirname "$0")/.."

if ! command -v docker >/dev/null 2>&1; then
  echo "==> Installing Docker from the distribution packages"
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq docker.io docker-compose-v2 || apt-get install -y -qq docker.io docker-compose-plugin
  systemctl enable --now docker
fi

if [ ! -f .env ]; then
  echo "==> Creating .env with freshly generated secrets"
  umask 077
  sed \
    -e "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=$(openssl rand -hex 24)|" \
    -e "s|^JWT_SECRET=.*|JWT_SECRET=$(openssl rand -hex 32)|" \
    -e "s|^WEBHOOK_SECRET=.*|WEBHOOK_SECRET=$(openssl rand -hex 32)|" \
    -e "s|^SEED_PASSWORD=.*|SEED_PASSWORD=${SEED_PASSWORD:-nobetci-demo-2026}|" \
    -e "s|^PUBLIC_BASE_URL=.*|PUBLIC_BASE_URL=${PUBLIC_BASE_URL:-http://group2.gdgoncampusyu.com}|" \
    -e "s|^SITE_ADDRESS=.*|SITE_ADDRESS=${SITE_ADDRESS:-:80}|" \
    .env.example > .env
  echo "    .env created. Add LLM_BASE_URL, LLM_API_KEY and LLM_MODEL, then run this script again."
fi
chmod 600 .env

echo "==> Building and starting"
docker compose up -d --build --remove-orphans

echo "==> Waiting for the API"
for _ in $(seq 1 40); do
  if curl -fsS http://127.0.0.1/api/health >/dev/null 2>&1; then
    echo "    healthy: $(curl -fsS http://127.0.0.1/api/settings/public)"
    exit 0
  fi
  sleep 3
done
echo "API did not become healthy. Recent logs:" >&2
docker compose logs --tail 60 api web >&2
exit 1
