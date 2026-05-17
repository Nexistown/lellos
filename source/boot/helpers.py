import re

import bcrypt
from starlette.responses import RedirectResponse

from source.boot.config import CONF_PASSWD_ROUNDS


def is_email_valid(email: str) -> bool:
    # This pattern covers most common email formats
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.fullmatch(pattern, email) is not None


# --- PASSWORD ---
def passwd(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(CONF_PASSWD_ROUNDS)).decode("utf-8")


def passwd_verify(password: str, hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hash.encode("utf-8"))


def is_password_valid(password: str) -> tuple[bool, list[dict]]:
    errors = []
    is_valid = True

    if not password or len(password) < 8:
        errors.append("A senha deve conter um mínimo de 8 caracteres")
    if not re.search(r"[a-z]", password or ""):
        errors.append("A senha deve conter ao menos um caractere minúsculo")
    if not re.search(r"[A-Z]", password or ""):
        errors.append("A senha deve conter ao menos um caractere maiúsculo")
    if not re.search(r"\d", password or ""):
        errors.append("A senha deve conter ao menos um dígito")
    if not re.search(r"[@$!%*?&]", password or ""):
        errors.append("A senha deve conter ao menos um caractere especial")

    if len(errors) > 0:
        is_valid = False

    return is_valid, errors


# --- URL ---
def redirect(url: str, session_cookie: dict = None):
    response = RedirectResponse(url=url, status_code=303)
    if session_cookie:
        response.set_cookie(**session_cookie)
    return response


def get_flashed_messages(request):
    return request.session.pop("flash", [])


def transform_to_float(value) -> float:
    from decimal import Decimal

    if value is None or value == "":
        return 0.0

    if isinstance(value, Decimal):
        return float(value)

    try:
        return float(value)
    except (ValueError, TypeError):
        return 0.0


def serialize_product(row, with_base_price: bool) -> dict:
    if hasattr(row, "_data"):
        row = row._data
    item = {
        "id": str(row["id"]),
        "name": row["name"],
        "description": row.get("description") or "",
        "image": row.get("image_key") or "",
        "image_url": row.get("image_url"),
        "popular": bool(row.get("popular")),
    }
    if with_base_price:
        item["basePrice"] = transform_to_float(row.get("base_price"))
        item["price"] = {"unit": transform_to_float(row.get("unit_price"))}
    else:
        item["price"] = {"unit": transform_to_float(row.get("unit_price"))}
    return item


def has_sizes(slug: str) -> bool:
    return slug.startswith("pizzas")


def format_brl(value) -> str:
    return f"R$ {transform_to_float(value):.2f}".replace(".", ",")


def mask_phone(digits: str) -> str:
    digits = "".join(c for c in (digits or "") if c.isdigit())
    if len(digits) < 8:
        return digits
    visible = digits[: len(digits) - 4]
    ddd, prefix = visible[:2], visible[2:]
    return f"({ddd}) {prefix}****"


def serialize_size(row) -> dict:
    return {
        "id": int(row.id),
        "key": row.size_key.lower(),
        "label": row.label,
        "multiplier": transform_to_float(row.multiplier),
        "allow_half": bool(int(getattr(row, "allow_half", 1) or 0)),
    }
