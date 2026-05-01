import logging

from source.boot.config import CONF_SESSION_COOKIE
from source.boot.helpers import is_email_valid, is_password_valid, passwd_verify
from source.models.user import User
from source.models.session import Session
from source.support.message import Message


class Auth:
    def __init__(self) -> None:
        self._message = Message()

    def message(self):
        return self._message

    async def attempt(self, email: str, password: str, role: str) -> User | None:
        self._message.error("Verifique os dados e tente novamente.").set_title("Ooops! Credenciais inválidas")

        if not is_email_valid(email):
            return None

        if not is_password_valid(password)[0]:
            return None

        user_found = await User().find_by_email(email)
        if not user_found:
            return None

        if not passwd_verify(password, user_found.password_hash):
            return None

        if user_found.role != role:
            return None

        return user_found

    async def login(self, req, email: str, password: str, role: str) -> bool | str:
        user = await self.attempt(email, password, role)
        if not user:
            return False

        session = Session().bootstrap(
            user.id,
            req.client.host,
            req.headers.get("user-agent")
        )
        await session.save()

        return session.session_id

    @staticmethod
    async def logout(session_id: str):
        session_found = await Session().find_by_session_id(session_id)
        if session_found:
            await session_found.destroy()

    @staticmethod
    async def user(request) -> User | None:
        session_id = request.cookies.get(CONF_SESSION_COOKIE)
        session = Session()
        if not (session := await session.find_by_session_id(session_id)):
            return None

        return await User().find_by_id(session.user_id)
