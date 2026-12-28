The front desk needs one total for a customer's bill. A bill is a list of jobs, and each job is a dictionary:

```python
jobs = [
    {"name": "tire change", "price": 20},
    {"name": "brake pads", "price": 15},
]
total_bill(jobs)  # 35
```

Write `total_bill(jobs)` in `bill.py`. It returns the prices added together. A customer can have **no jobs yet**, and then the total is `0`.
