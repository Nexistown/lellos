import logging

from fastapi import File, HTTPException, Request, UploadFile
from pydantic import BaseModel

from source.core.controller import Controller
from source.models.banner import Banner
from source.support.upload import Upload

LOG = logging.getLogger(__name__)

ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp"}
MAX_SIZE = 8 * 1024 * 1024  # 8 MB


class BannerPayload(BaseModel):
    title: str | None = None
    link_url: str | None = None
    sort_order: int = 0
    active: int = 1


class BannersAdmin(Controller):
    async def index(self, request: Request):
        rows = await Banner().order("sort_order ASC, id ASC").fetch(all=True)
        return [self._serialize(r) for r in rows]

    async def create(self, request: Request, payload: BannerPayload):
        b = Banner()
        b.image_url = None
        b.title = payload.title or None
        b.link_url = payload.link_url or None
        b.sort_order = payload.sort_order
        b.active = payload.active
        saved = await b.save()
        return self._serialize(saved)

    async def update(self, request: Request, id: int, payload: BannerPayload):
        b = await Banner().find("id = :id", id=id).fetch()
        if b is None:
            raise HTTPException(status_code=404, detail="banner not found")
        b.title = payload.title or None
        b.link_url = payload.link_url or None
        b.sort_order = payload.sort_order
        b.active = payload.active
        await b.save()
        return self._serialize(b)

    async def delete(self, request: Request, id: int):
        b = await Banner().find("id = :id", id=id).fetch()
        if b is None:
            raise HTTPException(status_code=404, detail="banner not found")
        await b.delete()
        return {"ok": True}

    async def image(self, request: Request, id: int, file: UploadFile = File(...)):
        b = await Banner().find("id = :id", id=id).fetch()
        if b is None:
            raise HTTPException(status_code=404, detail="banner not found")
        if file.content_type not in ALLOWED_MIME:
            raise HTTPException(status_code=415, detail="formato inválido (jpeg/png/webp)")
        content = await file.read()
        if len(content) > MAX_SIZE:
            raise HTTPException(status_code=413, detail="imagem maior que 8MB")
        await file.seek(0)

        upload = Upload()
        rel = upload.image(file, f"banner-{id}", width=1400, month_year_path=False)
        if rel is None:
            raise HTTPException(status_code=400, detail=upload.message().text())

        url = f"/{rel}"
        b.image_url = url
        await b.save()
        return {"id": id, "image_url": url}

    @staticmethod
    def _serialize(b) -> dict:
        return {
            "id": int(b.id),
            "title": b.title,
            "image_url": b.image_url,
            "link_url": b.link_url,
            "sort_order": int(b.sort_order or 0),
            "active": int(b.active or 0),
        }
