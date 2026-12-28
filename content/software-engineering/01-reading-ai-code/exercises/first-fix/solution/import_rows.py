"""Save the rows of a stock file, one at a time."""


def import_rows(rows: list[str], save) -> bool:
    """Call save(row) for every row. Return True only if every row was saved.

    save raises ValueError for a row it cannot store. One bad row must not stop the others.
    """
    all_saved = True
    for row in rows:
        try:
            save(row)
        except ValueError:
            print("could not save", row)
            all_saved = False
    return all_saved
