#!/usr/bin/env bash
set -Eeuo pipefail

if ! command -v docker >/dev/null 2>&1; then
  apt-get update -y
  DEBIAN_FRONTEND=noninteractive apt-get install -y docker.io docker-compose-v2 git curl lvm2 e2fsprogs
fi
systemctl enable --now docker
DEBIAN_FRONTEND=noninteractive apt-get install -y git curl lvm2 e2fsprogs

mkdir -p /run/rag-secrets
chmod 700 /run/rag-secrets
gcloud secrets versions access latest --secret=rag-db-password > /run/rag-secrets/db_password
gcloud secrets versions access latest --secret=app-secret-key > /run/rag-secrets/app_secret_key
chmod 600 /run/rag-secrets/*

REPO_DIR=/opt/unix-final
if [[ ! -d "$REPO_DIR/.git" ]]; then
  git clone https://github.com/cbrown0794/Unix-Final.git "$REPO_DIR"
else
  git -C "$REPO_DIR" pull --ff-only || true
fi
if [[ -f "$REPO_DIR/.env.example" && ! -f "$REPO_DIR/.env" ]]; then
  cp "$REPO_DIR/.env.example" "$REPO_DIR/.env"
fi
export DB_PASSWORD="$(cat /run/rag-secrets/db_password)"
export APP_SECRET_KEY="$(cat /run/rag-secrets/app_secret_key)"

export RAG_BLOCK_DEVICE="${RAG_BLOCK_DEVICE:-/dev/disk/by-id/google-rag-lvm-disk}"
bash "$REPO_DIR/scripts/setup-lvm.sh"
cd "$REPO_DIR"
COMPOSE=(docker compose -f docker-compose.yml -f docker-compose.rag.yml)
"${COMPOSE[@]}" up -d

EMBED_MODEL="${EMBED_MODEL:-nomic-embed-text}"
for attempt in $(seq 1 60); do
  if "${COMPOSE[@]}" exec -T ollama-a ollama list >/dev/null 2>&1; then break; fi
  [[ "$attempt" -lt 60 ]] || { echo 'Ollama did not become ready' >&2; exit 1; }
  sleep 5
done
if ! "${COMPOSE[@]}" exec -T ollama-a ollama list | grep -Fq "$EMBED_MODEL"; then
  "${COMPOSE[@]}" exec -T ollama-a ollama pull "$EMBED_MODEL"
fi
"${COMPOSE[@]}" --profile rag run --build --rm rag-ingest
