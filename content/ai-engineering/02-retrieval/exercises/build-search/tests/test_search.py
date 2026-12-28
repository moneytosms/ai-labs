import pytest
from search import recall_at_k, search


def chunks(**texts):
    return [{"id": name, "text": text} for name, text in texts.items()]


BIKES = chunks(
    metro="metro stem bolts torque 5 nm",
    hawk="hawk stem bolts torque 8 nm",
    gravel="gravel chain wear limit half percent",
)


def test_finds_the_right_bike():
    assert search(BIKES, "Metro stem torque?", k=1) == ["metro"]
    assert search(BIKES, "HAWK stem torque", k=1) == ["hawk"]


def test_returns_at_most_k_best_first():
    assert search(BIKES, "hawk stem torque", k=2) == ["hawk", "metro"]


def test_rare_words_count_for_more():
    docs = chunks(
        common="bolt paint frame grey",
        rare="derailleur paint frame grey",
        filler1="bolt saddle post clamp",
        filler2="bolt crank arm cap",
        filler3="bolt rack mount point",
    )
    assert search(docs, "bolt derailleur", k=1) == ["rare"], (
        "'bolt' is in most chunks, 'derailleur' in one. The rare word says more."
    )


def test_a_long_chunk_does_not_win_for_being_long():
    padding = " ".join(f"word{i}" for i in range(60))
    docs = chunks(long=f"brake pads {padding}", short="brake pads resin", other="chain oil")
    assert search(docs, "brake pads", k=2) == ["short", "long"], (
        "Both contain each query word once. The short chunk is more about them."
    )


def test_nothing_shared_means_nothing_returned():
    assert search(BIKES, "warranty refund policy") == [], (
        "No chunk shares a word with this. Returning something invites a made-up answer."
    )
    assert search(BIKES, "gravel warranty", k=3) == ["gravel"], "drop chunks that match nothing"


def test_recall_is_the_share_of_relevant_chunks_found():
    cases = [
        {"question": "metro torque", "relevant": ["metro", "gravel"]},
        {"question": "gravel chain", "relevant": ["gravel"]},
    ]
    assert recall_at_k(BIKES, cases, k=1) == pytest.approx(0.75), (
        "Case 1 finds 1 of 2 relevant ids (0.5), case 2 finds 1 of 1 (1.0). The mean is 0.75."
    )


def test_recall_depends_on_k():
    cases = [{"question": "hawk stem torque", "relevant": ["metro"]}]
    assert recall_at_k(BIKES, cases, k=1) == 0
    assert recall_at_k(BIKES, cases, k=2) == 1
