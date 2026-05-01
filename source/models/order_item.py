from datalayer import DataLayer


class OrderItem(DataLayer):
    def __init__(self) -> None:
        super().__init__(
            "order_items",
            ["order_id", "product_name", "unit_price", "qty", "subtotal"],
        )
