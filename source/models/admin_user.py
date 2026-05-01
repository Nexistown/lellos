from datalayer import DataLayer


class AdminUser(DataLayer):
    def __init__(self) -> None:
        super().__init__("admin_users", ["email", "name", "password_hash"])
