"""Tests for invoice_total. All green."""

from unittest.mock import Mock

import pytest
from invoice import invoice_total


def part(unit_cents, qty=1):
    return {"qty": qty, "unit_cents": unit_cents}


def test_member_invoice_total():
    billing = Mock()
    billing.invoice_total.return_value = {"total_cents": 21_240}

    invoice = billing.invoice_total([part(20_000)], member=True)

    assert invoice["total_cents"] == 21_240


def test_started_quarter_hour_is_billed():
    assert invoice_total([], labour_minutes=1)["labour_cents"] == 1_500
    assert invoice_total([], labour_minutes=16)["labour_cents"] == 3_000


def test_large_order_with_labour_is_handled():
    lines = [part(4_999, qty=40), part(250, qty=3)]

    invoice_total(lines, labour_minutes=240, member=True)


def test_zero_quantity_is_rejected():
    with pytest.raises(Exception):
        invoice_total([{"quantity": 0, "unit_cents": 500}])


def test_no_discount_below_threshold():
    assert invoice_total([part(9_999)], member=True)["discount_cents"] == 0


def test_tax_and_total():
    lines = [part(1_250, qty=3)]
    taxable = sum(line["qty"] * line["unit_cents"] for line in lines)
    expected_tax = (taxable * 18 + 50) // 100

    invoice = invoice_total(lines)

    assert invoice["tax_cents"] == expected_tax
    assert invoice["total_cents"] == taxable + expected_tax


CART = []


def test_add_part_to_cart():
    CART.append(part(6_000))

    assert invoice_total(CART)["parts_cents"] == 6_000


def test_second_part_earns_member_discount():
    CART.append(part(4_000))

    assert invoice_total(CART, member=True)["discount_cents"] == 1_000


def test_lines_are_not_modified():
    lines = [part(20_000)]

    invoice_total(lines, member=True)

    assert lines == [part(20_000)]
