import datetime
import uuid

from datalayer import DataLayer

from source.boot.config import CONF_SESSION_MAX_AGE


class Session(DataLayer):
    def __init__(self) -> None:
        super().__init__("sessions", ["session_id", "user_id", "expires_at"], timestamps=False)

    def bootstrap(self, user_id: str, ip_address: str, user_agent: str):
        self.user_id = user_id
        self.ip_address = ip_address
        self.user_agent = user_agent
        self.session_id = str(uuid.uuid4())
        self.expires_at = datetime.datetime.now() + datetime.timedelta(seconds=CONF_SESSION_MAX_AGE)
        return self

    async def find_by_session_id(self, session_id: str):
        return await self.find(
            "session_id = :sid AND expires_at > :now",
            sid=session_id,
            now=datetime.datetime.now(),
        ).fetch()
