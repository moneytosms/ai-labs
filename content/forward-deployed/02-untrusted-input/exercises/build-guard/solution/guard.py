"""The policy layer between a model and its tools. The rules are in the brief."""

from collections.abc import Callable
from dataclasses import dataclass, field

from redact import redact


class Denied(Exception):
    """The call was refused. The message says why."""


@dataclass(frozen=True)
class Tool:
    run: Callable[..., object]  # called as run(**args)
    params: dict[str, Callable[[object], bool]] = field(default_factory=dict)
    irreversible: bool = False
    outbound: bool = False
    returns_untrusted: bool = False


class Guard:
    def __init__(
        self,
        tools: dict[str, Tool],
        roles: dict[str, set[str]],
        approve: Callable[[str, dict], bool],
        secrets: list[str] | None = None,
    ):
        self.tools = tools
        self.roles = roles
        self.approve = approve
        self.secrets = [s for s in secrets or [] if s]
        self.tainted = False
        self.log: list[dict] = []

    def _record(self, role: str, name: str, args: dict, outcome: str, reason: str) -> None:
        """Already written: adds one line to the audit log, with secrets blanked out."""
        self.log.append(
            {
                "role": role,
                "tool": name,
                "args": redact(args, self.secrets),
                "outcome": outcome,
                "reason": redact(reason, self.secrets),
            }
        )

    def add_untrusted(self) -> None:
        """Call when untrusted text is put into the model's context."""
        self.tainted = True

    def tools_for(self, role: str) -> list[str]:
        return sorted(
            name
            for name in self.roles.get(role, set())
            if name in self.tools and not (self.tainted and self.tools[name].outbound)
        )

    def call(self, role: str, name: str, args: dict) -> object:
        reason = self._refusal(role, name, args)
        if reason:
            self._record(role, name, args, "denied", reason)
            raise Denied(reason)
        tool = self.tools[name]
        if tool.returns_untrusted:
            self.add_untrusted()
        try:
            result = tool.run(**args)
        except Exception as e:
            self._record(role, name, args, "error", str(e))
            raise
        self._record(role, name, args, "allowed", "")
        return result

    def _refusal(self, role: str, name: str, args: dict) -> str | None:
        if name not in self.tools_for(role):
            return f"{name} is not available to {role}"
        tool = self.tools[name]
        if set(args) != set(tool.params):
            return f"expected arguments {sorted(tool.params)}"
        for key, is_valid in tool.params.items():
            try:
                ok = is_valid(args[key])
            except Exception:
                ok = False
            if not ok:
                return f"bad value for {key}"
        if tool.irreversible and self.approve(name, args) is not True:
            return "not approved"
        return None
