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
