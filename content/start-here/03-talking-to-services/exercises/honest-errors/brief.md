The front desk screen says "None in stock" while the shelf is full. Other times it says "Out of stock" when nobody has any idea.

`screen.py` builds the message on that screen. Make it say exactly one of these. The fix may be in `stock_message`, in `fetch_count`, or in both:

| What happened | Message |
|---|---|
| success, count above 0 | `14 in stock` |
| success, count is 0 | `Out of stock` |
| status 400 to 499 | `We asked wrong (error 401)` |
| status 500 and up | `Stock service is broken (error 503)` |
| no reply: too slow or unreachable | `No answer from the stock service` |

The numbers 401, 503 and 14 are examples. Show whatever really came back.

You may rearrange the file as you like, as long as `stock_message(client, part, api_key)` stays.
