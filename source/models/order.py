from datalayer import DataLayer


class Order(DataLayer):
    def __init__(self) -> None:
        super().__init__("orders", ["customer_id", "subtotal", "total"])
