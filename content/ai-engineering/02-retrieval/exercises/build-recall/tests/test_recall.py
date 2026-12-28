import pytest
from recall import recall_at_k


def case(found, relevant):
    return {"found": list(found), "relevant": list(relevant)}


def test_everything_found_is_one():
    assert recall_at_k([case("ab", "a")], k=2) == 1


def test_it_is_the_share_of_relevant_ids_found():
    got = recall_at_k([case("bac", "ad")], k=2)
    assert got == pytest.approx(0.5), f"1 of the 2 relevant ids is in the top 2, you got {got}"


def test_only_the_first_k_count():
    cases = [case("xya", "a")]
    assert recall_at_k(cases, k=2) == 0, "'a' is third, so it is not in the top 2"
    assert recall_at_k(cases, k=3) == 1


def test_averages_over_the_cases():
    cases = [case("ab", "az"), case("g", "g")]
    got = recall_at_k(cases, k=2)
    assert got == pytest.approx(0.75), (
        f"the cases score 0.5 and 1.0, the average is 0.75, got {got}"
    )
