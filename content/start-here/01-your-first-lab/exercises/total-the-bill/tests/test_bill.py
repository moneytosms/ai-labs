from bill import total_bill


def job(name, price):
    return {"name": name, "price": price}


def test_one_job():
    assert total_bill([job("tire change", 20)]) == 20, "One job: the total is its price."


def test_every_job_counts():
    jobs = [job("tire change", 20), job("brake pads", 15), job("new chain", 30)]
    assert total_bill(jobs) == 65, "All three prices should be added, from first to last."


def test_two_jobs_with_the_same_price():
    jobs = [job("front brake", 15), job("rear brake", 15)]
    assert total_bill(jobs) == 30, "Two jobs can cost the same. Both still count."


def test_empty_bill_is_zero():
    assert total_bill([]) == 0, "No jobs means the total is the number 0, not None and not a crash."
