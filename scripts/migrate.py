"""Aplica migrações pendentes com yoyo-migrations.

Uso:
    poe migrate
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from yoyo import get_backend, read_migrations

MIGRATIONS_DIR = Path(__file__).resolve().parent.parent / "migrations"


def _build_url() -> str:
    load_dotenv()
    user = os.getenv("DATA_LAYER_USER", "root")
    password = os.getenv("DATA_LAYER_PASSWORD", "")
    host = os.getenv("DATA_LAYER_HOST", "localhost")
    port = os.getenv("DATA_LAYER_PORT", "3306")
    database = os.getenv("DATA_LAYER_DATABASE", "lellos")
    return f"mysql://{user}:{password}@{host}:{port}/{database}"


def main() -> int:
    backend = get_backend(_build_url())
    migrations = read_migrations(str(MIGRATIONS_DIR))
    with backend.lock():
        backend.apply_migrations(backend.to_apply(migrations))
    print("migrations: aplicadas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
