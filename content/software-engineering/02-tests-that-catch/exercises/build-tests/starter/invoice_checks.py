"""Your checks for invoice_total.

A check is a function whose name starts with check_. It receives an invoice_total function,
calls it, and asserts on what comes back. Use the function you are given, not an import:
the grader hands your checks broken versions of it.
"""

import pytest


def check_one_part_with_tax(invoice_total):
    invoice = invoice_total([{"qty": 1, "unit_cents": 1000}])
    assert invoice["total_cents"] == 1180


def check_zero_quantity_is_refused(invoice_total):
    with pytest.raises(ValueError):
        invoice_total([{"qty": 0, "unit_cents": 1000}])
