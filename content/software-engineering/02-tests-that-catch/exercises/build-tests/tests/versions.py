"""The real invoice rules, and copies of them that each contain one bug."""


def build(bug=None):
    def invoice_total(lines, labour_minutes=0, member=False):
        if bug != "accepts_bad_qty" and any(line["qty"] < 1 for line in lines):
            raise ValueError("qty must be at least 1")
        parts = sum(line["qty"] * line["unit_cents"] for line in lines)
        quarters = (labour_minutes + 14) // 15
        if bug == "labour_rounds_down":
            quarters = labour_minutes // 15
        labour = quarters * 1_500

        qualifies = member and parts >= 10_000
        if bug == "threshold_excluded":
            qualifies = member and parts > 10_000
        discount = 0
        if qualifies:
            base = parts + labour if bug == "discounts_labour" else parts
            discount = (base * 10 + 50) // 100
        if qualifies and bug == "edits_lines":
            for line in lines:
                line["unit_cents"] = line["unit_cents"] * 9 // 10

        taxable = parts - discount + labour
        tax = (taxable * 18 + 50) // 100
        if bug == "bankers_rounding":
            tax = round(taxable * 18 / 100)
        return {
            "parts_cents": parts,
            "discount_cents": discount,
            "labour_cents": labour,
            "tax_cents": tax,
            "total_cents": taxable + tax,
        }

    return invoice_total
