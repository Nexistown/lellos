"""
Importa bairros de uma cidade via ViaCEP e salva na tabela `neighborhoods`.

Uso:
    uv run python scripts/fetch_neighborhoods.py
    uv run python scripts/fetch_neighborhoods.py --city "Parnaíba" --uf PI
    uv run python scripts/fetch_neighborhoods.py --dry-run
"""
from __future__ import annotations

import argparse
import asyncio
import sys
import time

from dotenv import load_dotenv

from source.models.neighborhood import Neighborhood


def _fetch_viacep(city: str, uf: str) -> list[str]:
    import httpx

    bairros: set[str] = set()
    # ViaCEP requires logradouro >= 3 chars; use 3-letter prefixes covering the alphabet
    terms = [
        "rua", "ave", "tra", "pra", "rod", "est", "via", "bec",
        "ala", "boa", "bel", "cam", "dom", "res", "joa", "jos",
        "sao", "san", "nos", "cos", "pla", "por", "pes", "pre",
        "con", "fre", "ita", "jar", "lob", "mar", "nas", "oli",
        "par", "qua", "rei", "sel", "tel", "val", "zon",
    ]

    with httpx.Client(timeout=10, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as client:
        for t in terms:
            url = f"https://viacep.com.br/ws/{uf}/{city}/{t}/json/"
            try:
                resp = client.get(url)
                if resp.status_code == 200:
                    data = resp.json()
                    if isinstance(data, list):
                        for r in data:
                            if r.get("bairro"):
                                bairros.add(r["bairro"].strip())
            except Exception:
                pass
            time.sleep(0.2)

    return sorted(bairros, key=str.casefold)


async def main() -> int:
    parser = argparse.ArgumentParser(description="Importa bairros via ViaCEP")
    parser.add_argument("--city", default="Parnaíba")
    parser.add_argument("--uf", default="PI")
    parser.add_argument("--dry-run", action="store_true", help="Só mostra, não salva")
    args = parser.parse_args()

    load_dotenv()

    print(f"Buscando bairros de {args.city}/{args.uf} via ViaCEP…")
    bairros = _fetch_viacep(args.city, args.uf)
    print(f"Encontrados: {len(bairros)}")
    for b in bairros:
        print(f"  {b}")

    if args.dry_run:
        print("\n[dry-run] Nada foi salvo.")
        return 0

    if not bairros:
        print("Nenhum bairro encontrado. Verifique o nome da cidade e UF.", file=sys.stderr)
        return 1

    inserted = 0
    skipped = 0
    for name in bairros:
        existing = await Neighborhood().find(
            "name = :n AND city = :c AND uf = :u",
            n=name, c=args.city, u=args.uf.upper(),
        ).fetch()
        if existing:
            skipped += 1
            continue
        nb = Neighborhood()
        nb._timestamps = False
        nb.name = name
        nb.city = args.city
        nb.uf = args.uf.upper()
        await nb.save()
        inserted += 1

    print(f"\nInseridos: {inserted} | Já existentes: {skipped}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
