from source.boot.helpers import (
    format_brl,
    has_sizes,
    is_email_valid,
    is_password_valid,
    mask_phone,
    passwd,
    passwd_verify,
    transform_to_float,
)


class TestEmailValidation:
    def test_valid_emails(self):
        assert is_email_valid("a@b.co")
        assert is_email_valid("user.name+tag@example.com")

    def test_invalid_emails(self):
        assert not is_email_valid("not-an-email")
        assert not is_email_valid("@x.com")
        assert not is_email_valid("a@b")
        assert not is_email_valid("")


class TestPasswordHelpers:
    def test_passwd_hash_and_verify(self):
        h = passwd("Strong@1")
        assert h != "Strong@1"
        assert passwd_verify("Strong@1", h)
        assert not passwd_verify("wrong", h)

    def test_password_policy_valid(self):
        ok, errs = is_password_valid("Aa1@strong")
        assert ok is True
        assert errs == []

    def test_password_policy_violations(self):
        cases = ["short", "alllower1@", "ALLUPPER1@", "NoDigits@", "NoSpecial1A"]
        for pw in cases:
            ok, errs = is_password_valid(pw)
            assert ok is False
            assert len(errs) >= 1

    def test_password_policy_empty(self):
        ok, _ = is_password_valid("")
        assert ok is False


class TestNumberFormatters:
    def test_transform_to_float_decimal(self):
        from decimal import Decimal

        assert transform_to_float(Decimal("9.50")) == 9.5

    def test_transform_to_float_none_and_empty(self):
        assert transform_to_float(None) == 0.0
        assert transform_to_float("") == 0.0

    def test_transform_to_float_invalid(self):
        assert transform_to_float("abc") == 0.0

    def test_format_brl(self):
        assert format_brl(10) == "R$ 10,00"
        assert format_brl(99.5) == "R$ 99,50"


class TestMaskPhone:
    def test_mask_full(self):
        assert mask_phone("11987654321") == "(11) 98765****"

    def test_mask_with_formatting(self):
        assert mask_phone("(11) 98765-4321") == "(11) 98765****"

    def test_mask_too_short(self):
        assert mask_phone("123") == "123"

    def test_mask_none(self):
        assert mask_phone(None) == ""


class TestHasSizes:
    def test_pizza_slug(self):
        assert has_sizes("pizzas") is True
        assert has_sizes("pizzas-doces") is True

    def test_non_pizza(self):
        assert has_sizes("esfihas") is False
        assert has_sizes("bebidas") is False
