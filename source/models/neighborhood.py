from datalayer import DataLayer


class Neighborhood(DataLayer):
    def __init__(self) -> None:
        super().__init__("neighborhoods", ["name", "city", "uf"])
