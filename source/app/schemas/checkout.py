from pydantic import BaseModel, Field, field_validator


class CheckoutCustomer(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=10, max_length=20)

    @field_validator("phone")
    @classmethod
    def _digits_only(cls, v: str) -> str:
        digits = "".join(c for c in v if c.isdigit())
        if len(digits) < 10:
            raise ValueError("phone must have at least 10 digits")
        return digits


class CheckoutItem(BaseModel):
    product_id: int = Field(gt=0)
    qty: int = Field(gt=0, le=99)
    size_key: str | None = Field(default=None, max_length=4)
    half_product_id: int | None = Field(default=None, gt=0)
    edge_id: int | None = Field(default=None, gt=0)


class CheckoutPayload(BaseModel):
    customer: CheckoutCustomer
    items: list[CheckoutItem] = Field(min_length=1, max_length=50)
