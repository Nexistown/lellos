from datalayer import DataLayer


class User(DataLayer):
    def __init__(self) -> None:
        super().__init__("users", ["email", "name", "role", "password_hash"])

    async def find_by_email(self, email: str):
        return await self.find("email = :e", e=email).fetch()
