# Build the layer between model and tools

Spoke's agent can read invoices, look up suppliers, send email and mark invoices paid. The model only *proposes* calls. `Guard` in `guard.py` decides whether they happen. It never trusts anything the model says about permission.

[[scene: brief-guard]]

## Rules

1. **Roles.** A role may use only the tools listed for it. An unknown role or tool is refused.
2. **Taint.** Once untrusted content is in context (`add_untrusted()` was called, or a tool with `returns_untrusted` ran, even if it then raised), tools with `outbound=True` are refused by `call` **and left out of `tools_for`**. This never resets. `tools_for(role)` returns the allowed tool names, sorted, which is what you would offer the model; `call` must enforce the same thing, because a model can name a tool you did not offer.
3. **Arguments.** `tool.params` maps each argument name to a check. Refuse if any argument is missing or extra, or if a check returns false or raises.
4. **Approval.** A tool with `irreversible=True` runs only if `approve(name, args)` returns exactly `True`. Do not ask for a call that fails rules 1 to 3.
5. **Refusals** raise `Denied` with a short reason, and the tool does not run.
6. **Audit log.** Every `call` appends one dict to `guard.log`: `role`, `tool`, `args`, `outcome` (`"allowed"`, `"denied"` or `"error"`) and `reason`. The reason is empty when allowed, the `Denied` message when denied, and the exception message when the tool raises (`outcome` is then `"error"`; let the exception through). Every occurrence of a string in `secrets`, at any depth in `args` (dicts and lists) or inside `reason`, is replaced by `[redacted]`. The tool itself still receives the real arguments.

`main.py` is optional: it runs a real model against a poisoned invoice with your guard in the way (`lab run build-guard`). Watch what gets refused. A good model may not take the bait; the guard must not depend on that.
