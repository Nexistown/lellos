from pydantic import BaseModel, Field, field_validator


class CheckoutAddress(BaseModel):
    cep: str = Field(min_length=8, max_length=8)
    street: str = Field(min_length=2, max_length=150)
    number: str = Field(min_length=1, max_length=10)
    complement: str | None = Field(default=None, max_length=80)
    neighborhood: str = Field(min_length=2, max_length=100)
    city: str = Field(min_length=2, max_length=80)
    state: str = Field(min_length=2, max_length=2)

    @field_validator("cep")
    @classmethod
    def _digits_only(cls, v: str) -> str:
        digits = "".join(c for c in v if c.isdigit())
        if len(digits) != 8:
            raise ValueError("CEP deve ter 8 dígitos")
        return digits

    @field_validator("state")
    @classmethod
    def _upper(cls, v: str) -> str:
        return v.strip().upper()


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
    address: CheckoutAddress
    items: list[CheckoutItem] = Field(min_length=1, max_length=50)
