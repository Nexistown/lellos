from datalayer import DataLayer


class Setting(DataLayer):
    def __init__(self) -> None:
        super().__init__("settings", ["key_name"])
