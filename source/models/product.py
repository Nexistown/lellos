from datalayer import DataLayer


class Product(DataLayer):
    def __init__(self) -> None:
        super().__init__("products", ["category_id", "name"])
