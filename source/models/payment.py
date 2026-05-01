from datalayer import DataLayer


class Payment(DataLayer):
    def __init__(self) -> None:
        super().__init__("payments", ["order_id", "status", "amount"])
