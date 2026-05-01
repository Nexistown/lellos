from fastapi import HTTPException
from starlette.requests import Request

from source.models.auth import Auth


async def auth_middleware(request: Request):
    auth_user = await Auth.user(request)
    if not auth_user:
        raise HTTPException(status_code=303, headers={"Location": "/admin/login"})
