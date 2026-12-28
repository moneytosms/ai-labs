from prompt import build_prompt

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
