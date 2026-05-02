from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator


OrderStatus = Literal["aguardando", "pago", "preparo", "entrega", "entregue", "cancelado"]


class AdminOrderUpdate(BaseModel):
    status: OrderStatus | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def _at_least_one(self) -> "AdminOrderUpdate":
        if self.status is None and self.notes is None:
            raise ValueError("nada para atualizar")
        return self


class AdminProductWrite(BaseModel):
    category_id: int = Field(gt=0)
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=255)
    image_key: str | None = Field(default=None, max_length=60)
    unit_price: Decimal | None = Field(default=None, ge=0, max_digits=8, decimal_places=2)
    base_price: Decimal | None = Field(default=None, ge=0, max_digits=8, decimal_places=2)
    popular: bool = False
    active: bool = True

    @model_validator(mode="after")
    def _xor_price(self) -> "AdminProductWrite":
        has_unit = self.unit_price is not None
        has_base = self.base_price is not None
        if has_unit == has_base:
            raise ValueError("informe exatamente um entre unit_price e base_price")
        return self


class AdminProductPatch(BaseModel):
    category_id: int | None = Field(default=None, gt=0)
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=255)
    image_key: str | None = Field(default=None, max_length=60)
    unit_price: Decimal | None = Field(default=None, ge=0, max_digits=8, decimal_places=2)
    base_price: Decimal | None = Field(default=None, ge=0, max_digits=8, decimal_places=2)
    popular: bool | None = None
    active: bool | None = None


class AdminSettingsPatch(BaseModel):
    values: dict[str, str] = Field(min_length=1, max_length=50)


class BusinessHourEntry(BaseModel):
    id: int | None = Field(default=None, gt=0)
    weekday: int = Field(ge=0, le=6)
    open: bool
    opens_at: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}(:\d{2})?$")
    closes_at: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}(:\d{2})?$")


class BusinessHoursReplace(BaseModel):
    days: list[BusinessHourEntry] = Field(min_length=7, max_length=7)

    @model_validator(mode="after")
    def _seven_distinct(self) -> "BusinessHoursReplace":
        weekdays = {d.weekday for d in self.days}
        if len(weekdays) != 7:
            raise ValueError("dias 0-6 obrigatórios e distintos")
        return self
