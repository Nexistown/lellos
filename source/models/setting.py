from datalayer import DataLayer


class Setting(DataLayer):
    def __init__(self) -> None:
        super().__init__("settings", [], "key_name", False)

    async def find_settings(self, keys: list[str] | None = None):
        query = self.find().columns("key_name, value")
        if not keys:
            settings = await query.fetch(True)
        else:
            settings = await query.in_("key_name", keys).fetch(True)

        return self._transform_dict(settings)

    async def find_setting(self, key: str, default: str = ""):
        settings = await self.find_settings([key])
        return settings.get(key, default)

    def _transform_dict(self, settings) -> dict[str, str]:
        data = {}
        for setting in settings:
            if isinstance(setting, dict):
                data[setting["key_name"]] = setting.get("value") or ""
            else:
                data[setting.key_name] = setting.value or ""
        return data
