from datalayer import DataLayer


class Customer(DataLayer):
    def __init__(self) -> None:
        super().__init__("customers", [
            "name", "phone",
            "cep", "street", "number", "complement",
            "neighborhood", "city", "state",
        ])
