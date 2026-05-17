from datalayer import DataLayer


class DeliveryZone(DataLayer):
    def __init__(self) -> None:
        super().__init__("delivery_zones", [
            "name", "fee", "free_delivery_min", "active",
        ])


class DeliveryZoneNeighborhood(DataLayer):
    def __init__(self) -> None:
        super().__init__("delivery_zone_neighborhoods", ["zone_id", "name"])
