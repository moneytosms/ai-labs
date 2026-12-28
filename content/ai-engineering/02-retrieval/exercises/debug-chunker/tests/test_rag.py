import pytest
from rag import build_prompt, chunk_words


def numbers(n):
    return " ".join(str(i) for i in range(1, n + 1))


def test_short_tail_is_kept():
    got = chunk_words(numbers(10), size=4, overlap=0)
    assert got == ["1 2 3 4", "5 6 7 8", "9 10"], f"the end of the manual is missing: {got}"


def test_text_shorter_than_one_chunk():
    assert chunk_words("torque 5 Nm", size=50, overlap=10) == ["torque 5 Nm"]
    assert chunk_words("", size=4, overlap=1) == []


def test_neighbours_share_exactly_the_overlap():
    got = chunk_words(numbers(10), size=4, overlap=1)
    assert got == ["1 2 3 4", "4 5 6 7", "7 8 9 10"], f"got {got}"


@pytest.mark.parametrize("length", range(1, 21))
@pytest.mark.parametrize("size, overlap", [(4, 0), (4, 1), (5, 3)])
def test_nothing_lost_or_repeated(length, size, overlap):
    got = [c.split() for c in chunk_words(numbers(length), size, overlap)]
    assert got, "no chunks at all"
    rebuilt = got[0] + [word for chunk in got[1:] for word in chunk[overlap:]]
    assert rebuilt == numbers(length).split(), f"{length} words, chunks {got}"
    assert all(len(chunk) == size for chunk in got[:-1]), f"only the last may be short: {got}"
    assert len(got) == 1 or len(got[-1]) > overlap, f"the last chunk adds nothing new: {got}"


CHUNKS = [
    {"id": "gx/chain", "text": "Replace the chain at 0.5 percent wear."},
    {"id": "e3/brakes", "text": "Use resin pads."},
    {"id": "e3/cockpit", "text": "Faceplate bolts 5 Nm."},
    {"id": "hawk/cockpit", "text": "Faceplate bolts 8 Nm."},
]


def source_lines(prompt):
    return [line for line in prompt.splitlines() if line.startswith("[")]


def test_each_id_stays_with_its_own_text():
    lines = source_lines(build_prompt("E3 stem torque?", CHUNKS, [0.1, 0.4, 2.0, 1.0], k=3))
    assert lines == [
        "[e3/cockpit] Faceplate bolts 5 Nm.",
        "[hawk/cockpit] Faceplate bolts 8 Nm.",
        "[e3/brakes] Use resin pads.",
    ], "A citation must point at the text beside it."


def test_equal_scores_do_not_crash():
    assert len(source_lines(build_prompt("?", CHUNKS, [1.0, 1.0, 1.0, 1.0], k=2))) == 2
