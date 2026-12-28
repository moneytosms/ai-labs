LABOR = 12  # per tire
TUBE = 8  # one new tube


def tire_change_price(tires):
    """The price of changing this many tires."""
    return tires * (LABOR + TUBE)
