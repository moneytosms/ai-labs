from import_rows import import_rows


def saver(bad=()):
    saved = []

    def save(row):
        if row in bad:
            raise ValueError(row)
        saved.append(row)

    return save, saved


def test_all_good_rows_give_true():
    save, saved = saver()
    assert import_rows(["pads", "chain"], save) is True
    assert saved == ["pads", "chain"]


def test_a_bad_row_gives_false():
    save, _ = saver(bad=["???"])
    got = import_rows(["pads", "???", "chain"], save)
    assert got is False, "A row was not saved, but the function still reported success."


def test_a_bad_row_does_not_stop_the_others():
    save, saved = saver(bad=["???"])
    import_rows(["pads", "???", "chain"], save)
    assert saved == ["pads", "chain"], "The rows after the bad one must still be saved."
