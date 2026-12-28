from hello import greeting


def test_greets_asha():
    got = greeting("Asha")
    assert got == "Hello, Asha! Welcome to Spoke.", (
        "Return the text (do not only print it), with the same punctuation as the brief."
    )


def test_uses_the_name_it_is_given():
    assert greeting("Ben") == "Hello, Ben! Welcome to Spoke.", (
        "The greeting must use the name passed in, not one typed into the text."
    )
