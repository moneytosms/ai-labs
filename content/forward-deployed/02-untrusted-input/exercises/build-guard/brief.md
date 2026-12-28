# Build the guard between model and tools

Spoke's agent can read invoices, look up suppliers, send email and mark invoices paid. The model only *asks* for a tool. Your `Guard` in `guard.py` decides whether it happens. It never takes the model's word about permission.

[[scene: brief-guard]]

You have done two pieces already: hiding tools once tainted, and `redact`. The log writer `_record` is written for you. Fill in `add_untrusted`, `tools_for` and `call`.

## A tool is a function plus some flags

```python
send = Tool(run=send_email, params={"to": is_spoke_address}, outbound=True)

send.run(to="a@spoke.example")  # calls send_email
send.params["to"]("a@spoke.example")  # True or False
raise Denied("send is not available")  # how you refuse
```

`call` receives `args` as a dict; `tool.run(**args)` passes its entries as named arguments.

## Rules, in the order to write them

1. **Roles.** A role may use only the tools listed for it. An unknown role or tool is refused.
2. **Taint.** Once untrusted text is in the model's **context** (everything it can read in one go: `add_untrusted()` was called, or a tool with `returns_untrusted` ran, **even if it raises**), tools with `outbound=True` are refused by `call` **and left out of `tools_for`**. This never resets. `tools_for(role)` returns the allowed names, sorted. `call` must check too, because a model can name a tool you did not offer.
3. **Arguments.** `tool.params` maps each argument name to a check. Refuse if one is missing or extra, or a check returns false or raises.
4. **Approval.** A tool with `irreversible=True` (it cannot be undone) runs only if `approve(name, args)` returns exactly `True`. Do not ask about a call that already failed rules 1 to 3.
5. **Refusals** raise `Denied` with a short reason, and the tool does not run.
6. **Audit log.** Every `call` uses `_record` once, with `outcome` `"allowed"`, `"denied"` or `"error"`. The reason is empty when allowed, the `Denied` message when denied, and the exception message when the tool raises. **Even if it raises**, record `"error"` and let the exception through.

**Success:** all tests pass. Then, if you like, `lab run build-guard` puts a real model in front of a poisoned invoice with your guard in the way. A good model may not take the bait; the guard must not depend on that.
