#!/bin/bash
set -e

cd /app

if [ -f alembic.ini ]; then
    echo "[entrypoint] Running migrations..."
    alembic upgrade head
else
    echo "[entrypoint] Skipping migrations (alembic.ini not found)"
fi

if [ -f seed.py ]; then
    echo "[entrypoint] Running seed..."
    python seed.py
else
    echo "[entrypoint] Skipping seed (seed.py not found)"
fi

exec flask run --host=0.0.0.0 --port=2103
