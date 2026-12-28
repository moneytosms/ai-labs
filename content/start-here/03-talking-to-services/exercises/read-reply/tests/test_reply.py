from reply import read_count


def test_reads_the_count():
    got = read_count('{"part": "inner-tube", "shop": "north", "in_stock": 14}')
    assert got == 14, "Return the number stored under 'in_stock', not the text and not the dict."


def test_an_empty_shelf():
    assert read_count('{"part": "bell", "in_stock": 0}') == 0


def test_other_order_and_spacing():
    text = '{\n  "in_stock": 3,\n  "note": "on the top shelf"\n}'
    assert read_count(text) == 3, "Parse the JSON. Counting characters or splitting text is fragile."
