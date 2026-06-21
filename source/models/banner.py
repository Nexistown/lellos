from datalayer import DataLayer


class Banner(DataLayer):
    def __init__(self) -> None:
        super().__init__("banners", ["image_url"])
