from datalayer import DataLayer


class BusinessHour(DataLayer):
    def __init__(self) -> None:
        super().__init__("business_hours", ["weekday"], timestamps=False)
