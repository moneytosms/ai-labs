import invoice_checks
import pytest
from versions import build

# What a customer or the shop would notice if each bug reached the till.
BUGS = {
    "threshold_excluded": "A member who buys exactly $100.00 of parts is refused the discount.",
    "labour_rounds_down": "A customer whose repair runs a few minutes over gets that time free.",
    "discounts_labour": "Members are getting money off the mechanic's time, not only off parts.",
    "bankers_rounding": "When tax lands on exactly half a cent, some invoices are a cent short "
    "of the accountant's figure.",
    "accepts_bad_qty": "An invoice with a quantity of zero or less goes through without complaint.",
    "edits_lines": "Printing a member's invoice twice gives a smaller total the second time.",
}


def run_checks(invoice_total):
    """Run every check against one version. Returns the failures as text."""
    failures = []
    checks = [(n, f) for n, f in vars(invoice_checks).items() if n.startswith("check_")]
    for name, check in checks:
        try:
            check(invoice_total)
        except KeyboardInterrupt:
            raise
        except BaseException as e:  # pytest.raises and pytest.skip do not raise Exception
            failures.append(f"{name}: {type(e).__name__}: {e}")
    return failures


def test_your_checks_accept_the_correct_code():
    assert any(n.startswith("check_") for n in vars(invoice_checks)), "Write a check_ function."
    failures = run_checks(build())
    assert not failures, (
        "These checks fail on correct code, so they expect the wrong thing. Reread the rules.\n"
        + "\n".join(failures)
    )


@pytest.mark.parametrize("bug", BUGS)
def test_your_checks_catch(bug):
    # A check that also fails on the correct code proves nothing about a bug.
    correct = {f.split(":")[0] for f in run_checks(build())}
    caught = {f.split(":")[0] for f in run_checks(build(bug))} - correct
    assert caught, f"This bug survived all your checks. {BUGS[bug]}"
