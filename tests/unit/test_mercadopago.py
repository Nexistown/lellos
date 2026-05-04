"""MercadoPago helpers — assinatura HMAC, mapping de status, payload."""
import hashlib
import hmac
from decimal import Decimal

from source.support.checkout import PricedItem
from source.support.mercadopago import MercadoPago


def _sig(secret: str, data_id: str, request_id: str, ts: str) -> str:
    manifest = f"id:{data_id};request-id:{request_id};ts:{ts};"
    return hmac.new(secret.encode(), manifest.encode(), hashlib.sha256).hexdigest()


class TestValidateSignature:
    def test_valid(self):
        sig = _sig("s3cr3t", "12345", "req-1", "1700000000")
        ok = MercadoPago.validate_signature(
            secret="s3cr3t",
            x_signature=f"ts=1700000000,v1={sig}",
            x_request_id="req-1",
            data_id="12345",
        )
        assert ok is True

    def test_wrong_signature(self):
        ok = MercadoPago.validate_signature(
            secret="s3cr3t",
            x_signature="ts=1700000000,v1=deadbeef",
            x_request_id="req-1",
            data_id="12345",
        )
        assert ok is False

    def test_missing_secret(self):
        assert MercadoPago.validate_signature(
            secret="", x_signature="ts=1,v1=x", x_request_id="r", data_id="1"
        ) is False

    def test_missing_signature(self):
        assert MercadoPago.validate_signature(
            secret="s", x_signature="", x_request_id="r", data_id="1"
        ) is False

    def test_malformed_signature(self):
        assert MercadoPago.validate_signature(
            secret="s", x_signature="garbage", x_request_id="r", data_id="1"
        ) is False

    def test_missing_v1(self):
        assert MercadoPago.validate_signature(
            secret="s", x_signature="ts=1700000000", x_request_id="r", data_id="1"
        ) is False


class TestMapStatus:
    def test_approved(self):
        assert MercadoPago.map_payment_status("approved") == ("approved", "pago")

    def test_rejected(self):
        assert MercadoPago.map_payment_status("rejected") == ("rejected", "cancelado")

    def test_cancelled(self):
        assert MercadoPago.map_payment_status("cancelled") == ("cancelled", "cancelado")

    def test_refunded(self):
        assert MercadoPago.map_payment_status("refunded") == ("refunded", "cancelado")

    def test_pending(self):
        assert MercadoPago.map_payment_status("in_process") == ("pending", None)

    def test_unknown_treated_as_pending(self):
        assert MercadoPago.map_payment_status("") == ("pending", None)


class TestPreferenceResult:
    def test_uses_init_point(self):
        mp = MercadoPago("token")
        mp._callback = {"id": "PREF1", "init_point": "https://prod"}
        assert mp.preference_result() == {
            "preference_id": "PREF1",
            "init_point": "https://prod",
        }

    def test_falls_back_to_sandbox(self):
        mp = MercadoPago("token")
        mp._callback = {"id": "PREF2", "sandbox_init_point": "https://sandbox"}
        assert mp.preference_result()["init_point"] == "https://sandbox"

    def test_empty_callback(self):
        mp = MercadoPago("token")
        mp._callback = {}
        assert mp.preference_result() == {"preference_id": "", "init_point": ""}


class TestItemsPayload:
    def test_simple_item(self):
        priced = [
            PricedItem(
                product={"id": 1, "name": "Coca"},
                half_product=None,
                size=None,
                edge=None,
                qty=2,
                unit_price=Decimal("10.00"),
                subtotal=Decimal("20.00"),
            )
        ]
        items = MercadoPago._items_payload(priced)
        assert items == [
            {"title": "Coca", "quantity": 2, "unit_price": 10.0, "currency_id": "BRL"}
        ]

    def test_pizza_with_half_and_size(self):
        priced = [
            PricedItem(
                product={"id": 1, "name": "Calabresa"},
                half_product={"id": 2, "name": "Frango"},
                size={"size_key": "G", "label": "Grande", "multiplier": Decimal("1.8")},
                edge=None,
                qty=1,
                unit_price=Decimal("90.00"),
                subtotal=Decimal("90.00"),
            )
        ]
        items = MercadoPago._items_payload(priced)
        assert items[0]["title"] == "Calabresa / Frango (Grande)"
