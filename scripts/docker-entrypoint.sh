#!/bin/sh
set -e

echo "[entrypoint] running yoyo migrations..."
python -m scripts.migrate

echo "[entrypoint] starting: $*"
exec "$@"
