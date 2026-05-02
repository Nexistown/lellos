from fastapi import HTTPException, Request

from source.app.schemas.admin import AdminSettingsPatch
from source.core.controller import Controller
from source.models.setting import Setting

PUBLIC_KEYS: tuple[str, ...] = (
    "store_name",
    "store_phone",
    "store_address",
    "delivery_fee",
    "payment_methods",
    "telegram_chat_id",
    "banner_text",
    "free_delivery_min",
    "delivery_time",
    "whatsapp",
    "instagram",
)
SECRET_KEYS: tuple[str, ...] = (
    "mp_access_token",
    "mp_webhook_secret",
    "mp_notification_url",
    "telegram_bot_token",
)


class Settings(Controller):
    async def show(self, request: Request):
        all_keys = list(PUBLIC_KEYS) + list(SECRET_KEYS)
        data = await Setting().find_settings(all_keys)
        out = {key: data.get(key, "") for key in PUBLIC_KEYS}
        out["_secrets"] = {key: bool(data.get(key)) for key in SECRET_KEYS}
        return out

    async def update(self, request: Request, payload: AdminSettingsPatch):
        unknown = [key for key in payload.values if key not in PUBLIC_KEYS and key not in SECRET_KEYS]
        if unknown:
            raise HTTPException(status_code=400, detail=f"keys não permitidas: {unknown}")

        for key, value in payload.values.items():
            setting = Setting()
            setting.key_name = key
            setting.value = value
            await setting.save()

        return await self.show(request)
