from datalayer import DataLayer


class PizzaSize(DataLayer):
    def __init__(self) -> None:
        super().__init__("pizza_sizes", ["size_key", "label", "multiplier"])
