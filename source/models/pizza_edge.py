from datalayer import DataLayer


class PizzaEdge(DataLayer):
    def __init__(self) -> None:
        super().__init__("pizza_edges", ["slug", "name", "extra_price"])
