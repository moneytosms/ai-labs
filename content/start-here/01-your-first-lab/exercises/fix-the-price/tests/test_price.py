from price import tire_change_price


def test_one_tire():
    assert tire_change_price(1) == 20, "1 tire is 12 labor plus 8 for its tube."


def test_two_tires():
    assert tire_change_price(2) == 40, "2 tires cost twice as much as 1. Count the tubes."


def test_a_family_of_bikes():
    assert tire_change_price(6) == 120, "6 tires need 6 lots of labor and 6 tubes."


def test_no_tires_is_free():
    assert tire_change_price(0) == 0, "No tires changed, so nothing to pay."
