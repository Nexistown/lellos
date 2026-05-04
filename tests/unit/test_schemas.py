"""Validações Pydantic — sem persistência."""
import pytest
from pydantic import ValidationError

from source.app.schemas.admin import (
    AdminOrderUpdate,
    AdminProductWrite,
    BusinessHoursReplace,
)
from source.app.schemas.checkout import (
    CheckoutCustomer,
    CheckoutItem,
    CheckoutPayload,
)


class TestCheckoutCustomer:
    def test_phone_strips_non_digits(self):
        c = CheckoutCustomer(name="Foo", phone="(11) 98765-4321")
        assert c.phone == "11987654321"

    def test_phone_too_short_raises(self):
        with pytest.raises(ValidationError):
            CheckoutCustomer(name="Foo", phone="123")

    def test_name_too_short(self):
        with pytest.raises(ValidationError):
            CheckoutCustomer(name="x", phone="11987654321")


class TestCheckoutItem:
    def test_qty_must_be_positive(self):
        with pytest.raises(ValidationError):
            CheckoutItem(product_id=1, qty=0)

    def test_qty_max(self):
        with pytest.raises(ValidationError):
            CheckoutItem(product_id=1, qty=100)

    def test_size_key_max_length(self):
        with pytest.raises(ValidationError):
            CheckoutItem(product_id=1, qty=1, size_key="LONG5")


class TestCheckoutPayload:
    def test_empty_items_rejected(self):
        with pytest.raises(ValidationError):
            CheckoutPayload(
                customer=CheckoutCustomer(name="Foo", phone="11987654321"),
                items=[],
            )

    def test_too_many_items(self):
        items = [CheckoutItem(product_id=1, qty=1) for _ in range(51)]
        with pytest.raises(ValidationError):
            CheckoutPayload(
                customer=CheckoutCustomer(name="Foo", phone="11987654321"),
                items=items,
            )


class TestAdminProductWrite:
    def test_unit_only_ok(self):
        p = AdminProductWrite(category_id=1, name="Coca", unit_price="10.00")
        assert p.base_price is None

    def test_base_only_ok(self):
        p = AdminProductWrite(category_id=1, name="Pizza", base_price="50.00")
        assert p.unit_price is None

    def test_neither_rejected(self):
        with pytest.raises(ValidationError):
            AdminProductWrite(category_id=1, name="X")

    def test_both_rejected(self):
        with pytest.raises(ValidationError):
            AdminProductWrite(
                category_id=1, name="X", unit_price="1.00", base_price="2.00"
            )


class TestAdminOrderUpdate:
    def test_at_least_one(self):
        with pytest.raises(ValidationError):
            AdminOrderUpdate()

    def test_status_only(self):
        u = AdminOrderUpdate(status="pago")
        assert u.notes is None

    def test_notes_only(self):
        u = AdminOrderUpdate(notes="oi")
        assert u.status is None


class TestBusinessHoursReplace:
    def test_seven_distinct_required(self):
        with pytest.raises(ValidationError):
            BusinessHoursReplace(
                days=[
                    {"weekday": 0, "open": True},
                    {"weekday": 0, "open": True},
                    {"weekday": 1, "open": True},
                    {"weekday": 2, "open": True},
                    {"weekday": 3, "open": True},
                    {"weekday": 4, "open": True},
                    {"weekday": 5, "open": True},
                ]
            )

    def test_seven_valid(self):
        b = BusinessHoursReplace(
            days=[{"weekday": i, "open": True} for i in range(7)]
        )
        assert len(b.days) == 7
