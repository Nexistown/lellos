"""Cria um admin_user. Usado uma vez para semear o primeiro acesso.

Uso interativo:
    poe create-admin

Uso não-interativo (CI / scripts):
    ADMIN_EMAIL=foo@bar.com ADMIN_NAME="Foo" ADMIN_PASSWORD=secret poe create-admin
"""
from __future__ import annotations

import asyncio
import getpass
import os
import re
import sys

import bcrypt
from dotenv import load_dotenv

from source.boot.helpers import is_password_valid
from source.models.user import User

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _prompt(label: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default else ""
    while True:
        value = input(f"{label}{suffix}: ").strip()
        if not value and default:
            return default
        if value:
            return value
        print("Valor obrigatório.", file=sys.stderr)


def _prompt_password() -> str:
    while True:
        pw = getpass.getpass("Senha: ")
        ok, errors = is_password_valid(pw)
        if not ok:
            for err in errors:
                print(f"- {err}", file=sys.stderr)
            continue
        confirm = getpass.getpass("Confirme: ")
        if pw != confirm:
            print("Senhas não coincidem.", file=sys.stderr)
            continue
        return pw


def _validate_email(email: str) -> None:
    if not EMAIL_RE.match(email):
        raise SystemExit(f"E-mail inválido: {email!r}")


def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


async def _existing(email: str) -> dict | None:
    return await User().find("email = :email", email=email).fetch()


async def main() -> int:
    load_dotenv()

    email = os.environ.get("ADMIN_EMAIL") or _prompt("E-mail")
    _validate_email(email)

    if await _existing(email):
        print(f"Já existe um admin com email {email!r}.", file=sys.stderr)
        return 1

    name = os.environ.get("ADMIN_NAME") or _prompt("Nome")

    password = os.environ.get("ADMIN_PASSWORD")
    if password is None:
        password = _prompt_password()
    else:
        ok, errors = is_password_valid(password)
        if not ok:
            raise SystemExit("ADMIN_PASSWORD inválida:\n- " + "\n- ".join(errors))

    admin = User()
    admin.email = email
    admin.name = name
    admin.password_hash = _hash_password(password)
    admin.active = 1
    admin.role = "admin"
    saved = await admin.save()

    new_id = saved["id"] if isinstance(saved, dict) else saved.data().get("id")
    print(f"Admin criado: id={new_id} email={email}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
