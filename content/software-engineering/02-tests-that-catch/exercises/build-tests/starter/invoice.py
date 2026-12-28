"""Spoke's invoice rules. All money is in whole cents."""

MEMBER_THRESHOLD_CENTS = 10_000
QUARTER_HOUR_CENTS = 1_500
TAX_PERCENT = 18


def invoice_total(lines: list[dict], labour_minutes: int = 0, member: bool = False) -> dict:
    """Work out an invoice.

    lines is a list like [{"qty": 2, "unit_cents": 1250}].

    The rules:
    - Every qty is at least 1. Anything else raises ValueError.
    - Members get 10% off parts when parts come to $100.00 or more. Labour is never discounted.
    - Labour costs $15.00 for every quarter hour started.
    - Tax is 18% of everything after the discount. Half a cent rounds up.
    - The caller's lines are not changed.

    Returns parts_cents, discount_cents, labour_cents, tax_cents and total_cents.
    """
    if any(line["qty"] < 1 for line in lines):
        raise ValueError("qty must be at least 1")
    parts = sum(line["qty"] * line["unit_cents"] for line in lines)
    discount = 0
    if member and parts >= MEMBER_THRESHOLD_CENTS:
        discount = (parts * 10 + 50) // 100
    quarters = (labour_minutes + 14) // 15
    labour = quarters * QUARTER_HOUR_CENTS
    taxable = parts - discount + labour
    tax = (taxable * TAX_PERCENT + 50) // 100
    return {
        "parts_cents": parts,
        "discount_cents": discount,
        "labour_cents": labour,
        "tax_cents": tax,
        "total_cents": taxable + tax,
    }
