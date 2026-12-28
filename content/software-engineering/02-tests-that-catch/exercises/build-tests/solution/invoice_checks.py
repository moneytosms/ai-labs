import pytest


def check_one_part_with_tax(invoice_total):
    invoice = invoice_total([{"qty": 1, "unit_cents": 1000}])
    assert invoice["total_cents"] == 1180


def check_member_discount_starts_at_exactly_100_dollars(invoice_total):
    lines = [{"qty": 1, "unit_cents": 10_000}]
    assert invoice_total(lines, member=True)["discount_cents"] == 1000


def check_labour_is_never_discounted(invoice_total):
    lines = [{"qty": 1, "unit_cents": 20_000}]
    assert invoice_total(lines, labour_minutes=60, member=True)["discount_cents"] == 2000


def check_a_started_quarter_hour_is_billed(invoice_total):
    assert invoice_total([], labour_minutes=16)["labour_cents"] == 3000


def check_half_a_cent_of_tax_rounds_up(invoice_total):
    assert invoice_total([{"qty": 1, "unit_cents": 25}])["tax_cents"] == 5


def check_zero_quantity_is_refused(invoice_total):
    with pytest.raises(ValueError):
        invoice_total([{"qty": 0, "unit_cents": 100}])


def check_the_lines_are_left_alone(invoice_total):
    lines = [{"qty": 1, "unit_cents": 20_000}]
    invoice_total(lines, member=True)
    assert lines == [{"qty": 1, "unit_cents": 20_000}]
