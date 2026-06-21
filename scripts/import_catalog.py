"""Importa produtos do catálogo (baseado no Anotaí como referência de preço).

Uso:
    poe import-catalog           # importa tudo
    poe import-catalog --dry-run # só mostra o que seria importado
    poe import-catalog --category esfihas
"""
from __future__ import annotations

import argparse
import asyncio
import sys
import unicodedata
import re

from datalayer.connection import Connection
from source.models.category import Category
from source.models.product import Product

# ---------------------------------------------------------------------------
# Catálogo — fonte: Anotaí (2026-06-21), validado contra iFood
# Pizzas e Milkshakes omitidos intencionalmente:
#   - Pizzas: catálogos listam tamanhos, não sabores — cadastrar manualmente
#   - Milkshakes: preços não disponíveis em nenhuma plataforma
# ---------------------------------------------------------------------------

CATALOG: dict[str, list[dict]] = {
    "esfihas": [
        # --- Salgadas ---
        {"name": "Alho/Mussarela",         "description": None,                                                        "price": 6.50},
        {"name": "Atum Cream Cheese",       "description": None,                                                        "price": 7.50},
        {"name": "Baiana",                  "description": "Calabresa, cebola, ovos e molho picante",                   "price": 6.50},
        {"name": "Baiana Mussarela",        "description": "Calabresa, cebola, ovos, molho picante e mussarela",        "price": 8.00},
        {"name": "Bacon/Mussarela",         "description": None,                                                        "price": 6.50},
        {"name": "Bauru",                   "description": "Presunto, tomate, mussarela e orégano",                     "price": 7.00},
        {"name": "Brócolis",                "description": None,                                                        "price": 6.50},
        {"name": "Brócolis/Bacon",          "description": None,                                                        "price": 7.00},
        {"name": "Caipira",                 "description": "Frango, milho e Catupiry",                                  "price": 7.00},
        {"name": "Calabresa",               "description": None,                                                        "price": 6.00},
        {"name": "Calabresa Fatiada",       "description": "Mussarela, calabresa e cebola",                             "price": 7.50},
        {"name": "Calabresa/Cream Cheese",  "description": None,                                                        "price": 8.00},
        {"name": "Calabresa/Mussarela",     "description": None,                                                        "price": 7.50},
        {"name": "Camarão",                 "description": "Mussarela ou Catupiry",                                     "price": 9.50},
        {"name": "Camarão/Cream Cheese",    "description": None,                                                        "price": 11.50},
        {"name": "Carne",                   "description": "Carne acém moída temperada",                                "price": 6.00},
        {"name": "Carne/Cream Cheese",      "description": None,                                                        "price": 8.00},
        {"name": "Carne/Mussarela",         "description": None,                                                        "price": 6.50},
        {"name": "Catubresa",               "description": "Calabresa e Catupiry",                                      "price": 6.50},
        {"name": "Cinco Queijos",           "description": "Mussarela, Catupiry, cheddar, parmesão e provolone",        "price": 8.00},
        {"name": "Dois Queijos",            "description": "Mussarela e Catupiry",                                      "price": 6.50},
        {"name": "Frango",                  "description": None,                                                        "price": 6.00},
        {"name": "Frango Catupiry",         "description": None,                                                        "price": 6.50},
        {"name": "Frango Cheddar",          "description": None,                                                        "price": 6.50},
        {"name": "Frango/Cream Cheese",     "description": None,                                                        "price": 8.00},
        {"name": "Frango Mussarela",        "description": None,                                                        "price": 6.50},
        {"name": "Grega",                   "description": "Mussarela, palmito, ervilha e azeitonas",                   "price": 6.50},
        {"name": "Lellos",                  "description": "Presunto, mussarela e bacon",                               "price": 7.00},
        {"name": "Leonardo",                "description": "Frango, milho e cheddar",                                   "price": 7.00},
        {"name": "Lombo",                   "description": "Mussarela ou Catupiry",                                     "price": 7.50},
        {"name": "Marguerita",              "description": "Mussarela, tomate e manjericão",                            "price": 6.50},
        {"name": "Matheus",                 "description": "Frango, mussarela e Catupiry",                              "price": 7.00},
        {"name": "Milho Verde",             "description": "Milho e mussarela",                                         "price": 6.50},
        {"name": "Moda da Casa",            "description": "Mussarela, calabresa, bacon e cebola",                      "price": 7.50},
        {"name": "Moda do Cliente",         "description": "Frango, calabresa, Catupiry e bacon",                       "price": 8.00},
        {"name": "Nordescheese",            "description": "Mussarela, carne de sol, geleia de pimenta, pimenta biquinho e cream cheese", "price": 9.50},
        {"name": "Nordestina",              "description": "Mussarela, carne de sol e cebola",                          "price": 7.00},
        {"name": "Nordestina Cream Cheese", "description": "Mussarela, carne de sol, cebola e cream cheese",            "price": 9.00},
        {"name": "Palmito",                 "description": "Mussarela e palmito",                                       "price": 6.00},
        {"name": "Pepperoni",               "description": "Mussarela e pepperoni",                                     "price": 7.50},
        {"name": "Portuguesa",              "description": "Presunto, ovos, cebola, mussarela e orégano",               "price": 7.50},
        {"name": "Predileto",               "description": "Frango, tomate, cream cheese e mussarela",                  "price": 8.00},
        {"name": "Presunto/Queijo",         "description": None,                                                        "price": 6.50},
        {"name": "Queijo",                  "description": None,                                                        "price": 6.00},
        {"name": "Quatro Queijos",          "description": "Mussarela, Catupiry, provolone e parmesão",                 "price": 7.00},
        {"name": "Siciliana",               "description": "Mussarela, presunto, bacon e manjericão",                   "price": 7.00},
        {"name": "Três Queijos",            "description": "Mussarela, Catupiry e provolone",                           "price": 6.50},
        # --- Doces ---
        {"name": "Abacaxi com Chocolate",   "description": None,                                                        "price": 7.50},
        {"name": "Banana Caramelizada",     "description": "Banana, chocolate branco, canela e açúcar",                 "price": 7.50},
        {"name": "Banana com Canela",       "description": None,                                                        "price": 7.50},
        {"name": "Banana Nevada",           "description": None,                                                        "price": 7.50},
        {"name": "Black White",             "description": "Chocolate preto e branco",                                  "price": 7.50},
        {"name": "Bombom",                  "description": "Chocolate e serenata de amor",                              "price": 7.50},
        {"name": "Brigadeiro",              "description": "Chocolate e granulado",                                     "price": 7.50},
        {"name": "Chocolate e Queijo",      "description": None,                                                        "price": 7.50},
        {"name": "Churros",                 "description": "Doce de leite, canela e açúcar",                            "price": 6.75},
        {"name": "Doce de Leite",           "description": None,                                                        "price": 7.50},
        {"name": "Kit Kat",                 "description": None,                                                        "price": 7.50},
        {"name": "Mms Chocolate Branco",    "description": None,                                                        "price": 7.50},
        {"name": "Mms Chocolate Preto",     "description": None,                                                        "price": 7.50},
        {"name": "Nutella",                 "description": None,                                                        "price": 7.50},
        {"name": "Oreo",                    "description": None,                                                        "price": 7.50},
        {"name": "Ouro Branco",             "description": None,                                                        "price": 7.50},
        {"name": "Ovomaltine",              "description": None,                                                        "price": 7.50},
        {"name": "Paçoca",                  "description": None,                                                        "price": 7.50},
        {"name": "Prestígio",               "description": None,                                                        "price": 7.50},
        {"name": "Romeu e Julieta",         "description": None,                                                        "price": 7.50},
        {"name": "Sensação",                "description": "Morango e chocolate",                                       "price": 7.50},
        {"name": "Uva com Chocolate",       "description": None,                                                        "price": 7.50},
    ],

    "combos": [
        {"name": "Combo Premium (4 Salgadas + 2 Doces + Refri)", "description": "Selecione os sabores de sua preferência", "price": 45.65},
        {"name": "Combo 5 Esfihas",  "description": "Carne, queijo, frango e calabresa",  "price": 28.75},
        {"name": "Combo 10 Esfihas", "description": "Carne, queijo, frango e calabresa",  "price": 55.00},
        {"name": "Combo 20 Esfihas", "description": "Carne, queijo, frango e calabresa",  "price": 100.00},
    ],

    "bebidas": [
        # Sucos 300ml
        {"name": "Suco de Maracujá 300ml",  "description": None, "price": 9.00},
        {"name": "Suco de Cajá 300ml",       "description": None, "price": 8.00},
        {"name": "Suco de Cupuaçu 300ml",    "description": None, "price": 7.00},
        {"name": "Suco de Goiaba 300ml",     "description": None, "price": 7.00},
        {"name": "Suco de Abacaxi 300ml",    "description": None, "price": 7.00},
        {"name": "Suco de Acerola 300ml",    "description": None, "price": 7.00},
        {"name": "Suco de Caju 300ml",       "description": None, "price": 6.00},
        {"name": "Suco de Laranja 300ml",    "description": None, "price": 6.00},
        # Refrigerantes
        {"name": "Coca-Cola 2l",             "description": None, "price": 15.00},
        {"name": "Coca-Cola 1,5l",           "description": None, "price": 12.00},
        {"name": "Coca-Cola 1l",             "description": None, "price": 10.00},
        {"name": "Coca-Cola Lata",           "description": None, "price": 7.00},
        {"name": "Coca-Cola Zero Lata",      "description": None, "price": 7.00},
        {"name": "Guaraná 2l",               "description": None, "price": 12.00},
        {"name": "Guaraná 1,5l",             "description": None, "price": 10.50},
        {"name": "Guaraná 1l",               "description": None, "price": 9.00},
        {"name": "Guaraná Lata",             "description": None, "price": 6.00},
        {"name": "Sprite 2l",                "description": None, "price": 12.00},
        {"name": "Sprite Lata",              "description": None, "price": 6.00},
        {"name": "Fanta Uva 2l",             "description": None, "price": 13.00},
        {"name": "Fanta Uva Lata",           "description": None, "price": 6.00},
        {"name": "H2O",                      "description": None, "price": 6.50},
        {"name": "Água com Gás",             "description": None, "price": 5.00},
        {"name": "Água Mineral",             "description": None, "price": 5.00},
    ],

    # Milkshake: preços não listados em nenhuma plataforma — usar placeholder, cliente revisa
    "milkshakes": [
        {"name": "Milk-shake 300ml", "description": "Escolha o sabor de sua preferência", "price": 15.00},
        {"name": "Milk-shake 500ml", "description": "Escolha o sabor de sua preferência", "price": 20.00},
    ],

    # Pizzas: catálogos listam só tamanho, não sabores.
    # base_price = preço tamanho P (R$30 no Anotaí, multiplier 1.00).
    # Cliente revisa sabores e preços pelo painel admin.
    "pizzas": [
        {"name": "Mussarela",         "description": "Molho de tomate e mussarela",                            "price": 30.00},
        {"name": "Calabresa",         "description": "Molho de tomate, calabresa e cebola",                    "price": 30.00},
        {"name": "Frango c/ Catupiry","description": "Molho de tomate, frango desfiado e Catupiry",            "price": 30.00},
        {"name": "Portuguesa",        "description": "Molho de tomate, presunto, ovo, cebola e mussarela",     "price": 30.00},
        {"name": "Quatro Queijos",    "description": "Mussarela, Catupiry, provolone e parmesão",              "price": 30.00},
        {"name": "Frango c/ Requeijão","description": "Molho de tomate, frango desfiado e requeijão",          "price": 30.00},
        {"name": "Pepperoni",         "description": "Molho de tomate, mussarela e pepperoni",                 "price": 30.00},
        {"name": "Palmito",           "description": "Molho de tomate, mussarela e palmito",                   "price": 30.00},
        {"name": "Marguerita",        "description": "Molho de tomate, mussarela, tomate e manjericão",        "price": 30.00},
        {"name": "Frango c/ Cheddar", "description": "Molho de tomate, frango desfiado e cheddar",             "price": 30.00},
        {"name": "Nordestina",        "description": "Molho de tomate, carne de sol, cebola e mussarela",      "price": 30.00},
        {"name": "Baiana",            "description": "Molho de tomate, calabresa, cebola e pimenta",           "price": 30.00},
        {"name": "Frango c/ Milho",   "description": "Molho de tomate, frango desfiado, milho e Catupiry",     "price": 30.00},
        {"name": "Toscana",           "description": "Molho de tomate, linguiça toscana, pimentão e cebola",   "price": 30.00},
        {"name": "Chocolate",         "description": "Base de chocolate, mussarela e leite condensado",        "price": 30.00},
        {"name": "Prestígio",         "description": "Chocolate, coco ralado e leite condensado",              "price": 30.00},
    ],
}


def _normalize(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


async def main(dry_run: bool, only_category: str | None) -> int:
    categories = await Category().find("active = 1").fetch(all=True)
    cat_by_slug: dict[str, int] = {c.slug: int(c.id) for c in categories}

    inserted = skipped = 0

    for slug, items in CATALOG.items():
        if only_category and slug != only_category:
            continue

        cat_id = cat_by_slug.get(slug)
        if cat_id is None:
            print(f"[SKIP] categoria '{slug}' não encontrada no banco — rode `poe seed` primeiro")
            continue

        existing_products = await Product().find("category_id = :cid", cid=cat_id).fetch(all=True)
        existing_norms = {_normalize(p.name) for p in existing_products}

        for item in items:
            norm_name = _normalize(item["name"])
            if norm_name in existing_norms:
                skipped += 1
                continue

            price_brl = f"R$ {item['price']:.2f}".replace(".", ",")
            if dry_run:
                print(f"  [DRY] [{slug}] {item['name']} — {price_brl}")
                inserted += 1
                continue

            p = Product()
            p.category_id = cat_id
            p.name = item["name"]
            p.description = item.get("description") or None
            if slug.startswith("pizzas"):
                p.base_price = item["price"]
            else:
                p.unit_price = item["price"]
            p.active = 1
            await p.save()
            print(f"  [OK ] [{slug}] {item['name']} — {price_brl}")
            inserted += 1
            existing_norms.add(norm_name)

    action = "seriam importados" if dry_run else "importados"
    print(f"\nTotal: {inserted} {action}, {skipped} já existiam")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Importa catálogo de produtos")
    parser.add_argument("--dry-run", action="store_true", help="Mostra o que seria importado sem inserir")
    parser.add_argument("--category", metavar="SLUG", help="Importa só uma categoria (ex: esfihas)")
    args = parser.parse_args()

    sys.exit(asyncio.run(main(dry_run=args.dry_run, only_category=args.category)))
