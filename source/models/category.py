from datalayer import DataLayer


class Category(DataLayer):
    def __init__(self) -> None:
        super().__init__("categories", ["slug", "label", "icon"], timestamps=False)
