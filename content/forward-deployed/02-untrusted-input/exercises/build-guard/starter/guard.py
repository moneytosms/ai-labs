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
        raise NotImplementedError

    def tools_for(self, role: str) -> list[str]:
        raise NotImplementedError

    def call(self, role: str, name: str, args: dict) -> object:
        raise NotImplementedError
