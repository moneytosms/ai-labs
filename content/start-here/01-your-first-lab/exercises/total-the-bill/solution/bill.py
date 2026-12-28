def total_bill(jobs):
    """Add up the price of every job. An empty list totals 0."""
    total = 0
    for job in jobs:
        total = total + job["price"]
    return total
