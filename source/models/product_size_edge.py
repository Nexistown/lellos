from datalayer import DataLayer


class ProductSizeEdge(DataLayer):
    def __init__(self) -> None:
        super().__init__(
            "product_size_edges",
            ["product_id", "pizza_size_id", "pizza_edge_id"],
            timestamps=False,
        )
