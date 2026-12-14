#!/bin/sh
# Creates .env with strong random secrets (refuses to overwrite). chmod 600.
set -eu
cd "$(dirname "$0")/.."
[ -e .env ] && { echo ".env already exists — not overwriting"; exit 1; }
rnd() { openssl rand -hex "$1"; }
sed -e "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=$(rnd 24)|" \
    -e "s|^N8N_ENCRYPTION_KEY=.*|N8N_ENCRYPTION_KEY=$(rnd 32)|" .env.example > .env
chmod 600 .env
echo ".env created (mode 600). BACK UP N8N_ENCRYPTION_KEY somewhere safe — without it credentials are unrecoverable."
