"""Configuração global de testes — fixtures de DB e cliente HTTP."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Override env ANTES de qualquer import de modelo/app.
os.environ.setdefault("DATA_LAYER_DRIVER", "mariadb")
os.environ.setdefault("DATA_LAYER_HOST", os.getenv("TEST_DB_HOST", "localhost"))
os.environ.setdefault("DATA_LAYER_PORT", os.getenv("TEST_DB_PORT", "3306"))
os.environ.setdefault("DATA_LAYER_USER", os.getenv("TEST_DB_USER", "local_user"))
os.environ.setdefault(
    "DATA_LAYER_PASSWORD", os.getenv("TEST_DB_PASSWORD", "local_password")
)
os.environ["DATA_LAYER_DATABASE"] = os.getenv("TEST_DB_DATABASE", "lellos_test")
os.environ.setdefault("SESSION_SECRET_KEY", "test-secret-key-please-change")
os.environ["APP_ENV"] = "test"


def _db_available() -> bool:
    import pymysql

    try:
        conn = pymysql.connect(
            host=os.environ["DATA_LAYER_HOST"],
            port=int(os.environ["DATA_LAYER_PORT"]),
            user=os.environ["DATA_LAYER_USER"],
            password=os.environ["DATA_LAYER_PASSWORD"],
            connect_timeout=2,
        )
        conn.close()
        return True
    except Exception:
        return False


DB_AVAILABLE = _db_available()
needs_db = pytest.mark.skipif(
    not DB_AVAILABLE, reason="MariaDB de teste indisponível em localhost:3306"
)


@pytest.fixture(scope="session")
def _prepare_test_db():
    """Cria DB de teste, aplica migrations, dropa ao fim."""
    if not DB_AVAILABLE:
        yield
        return

    import pymysql

    db_name = os.environ["DATA_LAYER_DATABASE"]
    user = os.environ["DATA_LAYER_USER"]
    root_password = os.getenv("MARIADB_ROOT_PASSWORD", "root_password")

    conn = pymysql.connect(
        host=os.environ["DATA_LAYER_HOST"],
        port=int(os.environ["DATA_LAYER_PORT"]),
        user="root",
        password=root_password,
    )
    try:
        with conn.cursor() as cur:
            cur.execute(f"DROP DATABASE IF EXISTS `{db_name}`")
            cur.execute(
                f"CREATE DATABASE `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            cur.execute(
                f"GRANT ALL PRIVILEGES ON `{db_name}`.* TO '{user}'@'%'"
            )
            cur.execute("FLUSH PRIVILEGES")
        conn.commit()
    finally:
        conn.close()

    from yoyo import get_backend, read_migrations

    url = (
        f"mysql://{user}:{os.environ['DATA_LAYER_PASSWORD']}@"
        f"{os.environ['DATA_LAYER_HOST']}:{os.environ['DATA_LAYER_PORT']}/{db_name}"
    )
    backend = get_backend(url)
    migrations = read_migrations(str(ROOT / "migrations"))
    with backend.lock():
        backend.apply_migrations(backend.to_apply(migrations))

    yield

    conn = pymysql.connect(
        host=os.environ["DATA_LAYER_HOST"],
        port=int(os.environ["DATA_LAYER_PORT"]),
        user="root",
        password=root_password,
    )
    try:
        with conn.cursor() as cur:
            cur.execute(f"DROP DATABASE IF EXISTS `{db_name}`")
        conn.commit()
    finally:
        conn.close()


def _truncate_all() -> None:
    import pymysql

    db_name = os.environ["DATA_LAYER_DATABASE"]
    conn = pymysql.connect(
        host=os.environ["DATA_LAYER_HOST"],
        port=int(os.environ["DATA_LAYER_PORT"]),
        user=os.environ["DATA_LAYER_USER"],
        password=os.environ["DATA_LAYER_PASSWORD"],
        database=db_name,
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT table_name FROM information_schema.tables
                WHERE table_schema = %s
                  AND table_name NOT LIKE '\\_yoyo%%'
                """,
                (db_name,),
            )
            tables = [row[0] for row in cur.fetchall()]
            cur.execute("SET FOREIGN_KEY_CHECKS=0")
            for t in tables:
                cur.execute(f"TRUNCATE TABLE `{t}`")
            cur.execute("SET FOREIGN_KEY_CHECKS=1")
        conn.commit()
    finally:
        conn.close()


@pytest.fixture
def db(_prepare_test_db):
    """Estado limpo de DB para testes que tocam persistência."""
    if not DB_AVAILABLE:
        pytest.skip("MariaDB indisponível")
    _truncate_all()
    yield


@pytest.fixture
async def seed_baseline(db):
    """Categorias, tamanhos, horários abertos, settings vazias."""
    from source.models.business_hour import BusinessHour
    from source.models.category import Category
    from source.models.pizza_size import PizzaSize
    from source.models.setting import Setting
    from datalayer.connection import Connection

    categories = [
        ("esfihas", "Esfihas", "esfiha.svg", 1),
        ("pizzas", "Pizzas", "pizza.svg", 2),
        ("combos", "Combos", "combo.svg", 3),
        ("bebidas", "Bebidas", "bebidas.svg", 4),
    ]
    cat_ids: dict[str, int] = {}
    for slug, label, icon, sort in categories:
        cat = Category()
        cat._timestamps = False
        cat.slug = slug
        cat.label = label
        cat.icon = icon
        cat.sort_order = sort
        cat.active = 1
        await cat.save()
        row = await Category().find("slug = :s", s=slug).fetch()
        cat_ids[slug] = int(row.id)

    sizes = [
        ("P", "Pequena", "1.00", 1),
        ("M", "Média", "1.40", 2),
        ("G", "Grande", "1.80", 3),
        ("GG", "Família", "2.20", 4),
    ]
    for key, label, mult, sort in sizes:
        s = PizzaSize()
        s._timestamps = False
        s.size_key = key
        s.label = label
        s.multiplier = mult
        s.sort_order = sort
        await s.save()

    for weekday in range(7):
        bh = BusinessHour()
        bh._timestamps = False
        bh.weekday = weekday
        bh.open = 1
        bh.opens_at = "00:00:00"
        bh.closes_at = "23:59:00"
        await bh.save()

    driver = await Connection.driver()
    grammar = Connection.grammar()
    settings = [
        ("delivery_fee", "0.00"),
        ("free_delivery_min", "0.00"),
        ("mp_access_token", ""),
        ("mp_webhook_secret", ""),
        ("telegram_bot_token", ""),
        ("telegram_chat_id", ""),
    ]
    for key, value in settings:
        sql, params = grammar.translate(
            "INSERT IGNORE INTO settings (key_name, value) VALUES (:k, :v)",
            {"k": key, "v": value},
        )
        await driver.execute(sql, params)

    return {"categories": cat_ids}


@pytest.fixture
async def make_product(seed_baseline):
    """Factory de produto para testes."""
    from source.models.product import Product

    cat_ids = seed_baseline["categories"]

    async def _make(
        *,
        slug: str = "bebidas",
        name: str = "Coca 2L",
        unit_price: str | None = "10.00",
        base_price: str | None = None,
        active: int = 1,
        popular: int = 0,
    ):
        p = Product()
        p.category_id = cat_ids[slug]
        p.name = name
        p.image_key = name.lower().replace(" ", "-")
        if unit_price is not None:
            p.unit_price = unit_price
        if base_price is not None:
            p.base_price = base_price
        p.popular = popular
        p.active = active
        return await p.save()

    return _make


@pytest.fixture
async def admin_user(db):
    """Cria admin com password conhecida."""
    from source.boot.helpers import passwd
    from source.models.user import User

    u = User()
    u.email = "test-admin@lellos.local"
    u.name = "Test Admin"
    u.role = "admin"
    u.password_hash = passwd("Senha@Forte1")
    u.active = 1
    saved = await u.save()
    return {"id": saved.id, "email": u.email, "password": "Senha@Forte1"}


@pytest.fixture
def client(db):
    """FastAPI TestClient com DB limpo."""
    from fastapi.testclient import TestClient

    from main import app

    with TestClient(app) as c:
        yield c


@pytest.fixture
def client_no_db():
    """Cliente sem dependência de DB (usa app real, mas testes não persistem)."""
    from fastapi.testclient import TestClient

    from main import app

    with TestClient(app) as c:
        yield c
