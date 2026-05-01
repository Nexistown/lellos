from datalayer import DataLayer


class Session(DataLayer):
    def __init__(self) -> None:
        super().__init__("sessions", ["id", "admin_user_id", "expires_at"])
