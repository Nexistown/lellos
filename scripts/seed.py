"""Popula o banco com dados mínimos para o ambiente local.

Uso:
    poe seed
"""
from __future__ import annotations

import asyncio
import sys

from datalayer import DataLayer
from datalayer.connection import Connection

from scripts.create_admin import main as create_admin
from source.models.category import Category
from source.models.pizza_edge import PizzaEdge
from source.models.pizza_size import PizzaSize


CATEGORIES = [
    {"slug": "esfihas", "label": "Esfihas", "icon": "esfiha.svg", "sort_order": 1},
    {"slug": "pizzas", "label": "Pizzas", "icon": "pizza.svg", "sort_order": 2},
    {"slug": "combos", "label": "Combos", "icon": "combo.svg", "sort_order": 3},
    {"slug": "bebidas", "label": "Bebidas", "icon": "bebidas.svg", "sort_order": 4},
    {"slug": "milkshakes", "label": "Milk Shake", "icon": "bebidas.svg", "sort_order": 5},
]

PIZZA_SIZES = [
    {"size_key": "P",  "label": "Pequena (4 fatias)",   "multiplier": "1.00", "allow_half": 0, "sort_order": 1},
    {"size_key": "M",  "label": "Média (6 fatias)",     "multiplier": "1.40", "allow_half": 1, "sort_order": 2},
    {"size_key": "G",  "label": "Grande (8 fatias)",    "multiplier": "1.80", "allow_half": 1, "sort_order": 3},
    {"size_key": "GG", "label": "Família (12 fatias)",  "multiplier": "2.20", "allow_half": 1, "sort_order": 4},
]

PIZZA_EDGES = [
    {"slug": "catupiry",  "name": "Catupiry",  "extra_price": "8.00",  "sort_order": 1},
    {"slug": "cheddar",   "name": "Cheddar",   "extra_price": "8.00",  "sort_order": 2},
    {"slug": "chocolate", "name": "Chocolate", "extra_price": "10.00", "sort_order": 3},
]

SETTINGS = [
    ("store_name", "Lellos Esfiharia e Pizzaria"),
    ("store_phone", ""),
    ("store_address", ""),
    ("delivery_fee", "0.00"),
    ("payment_methods", "pix,credito,debito,dinheiro"),
    ("mp_access_token", ""),
    ("telegram_bot_token", ""),
    ("telegram_chat_id", ""),
]


def _no_timestamps(record: DataLayer) -> DataLayer:
    record._timestamps = False
    return record


async def seed_categories() -> None:
    for entry in CATEGORIES:
        existing = await Category().find("slug = :slug", slug=entry["slug"]).fetch()
        target = existing if existing else _no_timestamps(Category())
        for k, v in entry.items():
            if getattr(target, k, None) != v:
                setattr(target, k, v)
        await target.save()
    print(f"categories: {len(CATEGORIES)} garantidas")


async def seed_pizza_sizes() -> None:
    for entry in PIZZA_SIZES:
        existing = await PizzaSize().find("size_key = :k", k=entry["size_key"]).fetch()
        target = existing if existing else PizzaSize()
        target._timestamps = False
        for k, v in entry.items():
            setattr(target, k, v)
        await target.save()
    print(f"pizza_sizes: {len(PIZZA_SIZES)} garantidos")


async def seed_pizza_edges() -> None:
    for entry in PIZZA_EDGES:
        existing = await PizzaEdge().find("slug = :s", s=entry["slug"]).fetch()
        if existing:
            continue
        edge = PizzaEdge()
        for k, v in entry.items():
            setattr(edge, k, v)
        await edge.save()
    print(f"pizza_edges: {len(PIZZA_EDGES)} garantidos")


async def seed_settings() -> None:
    driver = await Connection.driver()
    grammar = Connection.grammar()
    for key, value in SETTINGS:
        sql, params = grammar.translate(
            "INSERT IGNORE INTO settings (key_name, value) VALUES (:k, :v)",
            {"k": key, "v": value},
        )
        await driver.execute(sql, params)
    print(f"settings: {len(SETTINGS)} garantidos")


async def main() -> int:
    await create_admin()
    await seed_categories()
    await seed_pizza_sizes()
    await seed_pizza_edges()
    await seed_settings()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
