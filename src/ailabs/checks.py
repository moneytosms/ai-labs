"""Run the Check for an exercise against a folder of learner files."""

import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from ailabs.course import Exercise

TIMEOUT_SECONDS = 60
MAX_STRAY_FINDINGS = 2
MIN_REASON_CHARS = 15
MAX_OTHER_FAILURES = 8
GRADES = ("met", "partial", "missed")
_CHAIN_SEPARATOR = re.compile(
    r"^(?:The above exception was the direct cause of the following exception:"
    r"|During handling of the above exception, another exception occurred:)$",
    re.MULTILINE,
)


@dataclass(frozen=True)
class CheckResult:
    passed: bool
    summary: str  # one line, safe to show anywhere
    output: str = ""  # raw test output, build and debug only
    details: list[str] = field(default_factory=list)  # extra feedback, one line each

    @property
    def first_failure(self) -> str:
        """The first problem in output, so a learner has one thing to look at. "" if none."""
        if self.passed:
            return ""
        parts = re.split(r"^={3,} (?:FAILURES|ERRORS) ={3,}$", self.output, flags=re.MULTILINE)
        if len(parts) < 2:
            return self.output.strip()
        report = re.split(r"^={3,} .* ={3,}$", parts[1], flags=re.MULTILINE)[0]
        block = re.split(r"^_{3,} .+ _{3,}$", report, flags=re.MULTILINE)[1].strip()
        links = [link.strip() for link in _CHAIN_SEPARATOR.split(block) if link.strip()]
        return links[-1] if links else block


def check(exercise: Exercise, work_dir: Path) -> CheckResult:
    """Judge the learner files in work_dir. Never modifies work_dir."""
    if exercise.kind == "review":
        return _check_review(exercise, work_dir)
    if exercise.kind == "design":
        return _check_design(exercise, work_dir)
    return _check_tests(exercise, work_dir)


def _check_tests(exercise: Exercise, work_dir: Path) -> CheckResult:
    # The model endpoint is hidden so a check can never spend the learner's money.
    env = {k: v for k, v in os.environ.items() if not k.startswith("LAB_")}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    with tempfile.TemporaryDirectory(prefix="ailabs-") as tmp:
        run_dir = Path(tmp) / "run"
        shutil.copytree(work_dir, run_dir, ignore=shutil.ignore_patterns("__pycache__", ".git"))
        # Tests go in last, so an edited copy in the workspace can't replace them.
        shutil.copytree(exercise.path / "tests", run_dir, dirs_exist_ok=True)
        (run_dir / "pytest.ini").write_text("[pytest]\n")
        names = sorted(p.name for p in (exercise.path / "tests").glob("test_*.py"))
        process = subprocess.Popen(
            [sys.executable, "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider", *names],
            cwd=run_dir,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            start_new_session=True,
        )
        try:
            output, _ = process.communicate(timeout=TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            output, _ = process.communicate()
            return CheckResult(
                False, f"Stopped after {TIMEOUT_SECONDS}s. Is there an endless loop?", output
            )
    passed = process.returncode == 0
    lines = output.strip().splitlines()
    summary = lines[-1].strip("= ") if lines else "The tests produced no output"
    details = [] if passed else _other_failures(output)
    return CheckResult(passed, summary, output, details=details)


def _other_failures(output: str) -> list[str]:
    summary_parts = re.split(r"^={3,} short test summary info ={3,}$", output, flags=re.MULTILINE)
    if len(summary_parts) < 2:
        return []
    names = []
    for line in summary_parts[1].splitlines():
        if not line.startswith("FAILED "):
            continue
        node = line.removeprefix("FAILED ").split(" - ", 1)[0].strip()
        if "::" not in node:
            continue
        names.append(_readable_test_name(node.rsplit("::", 1)[1]))
    others = names[1:]
    if not others:
        return []
    lines = [f"Also failing: {name}" for name in others[:MAX_OTHER_FAILURES]]
    extra = len(others) - MAX_OTHER_FAILURES
    if extra > 0:
        lines.append(f"and {extra} more failing")
    return lines


def _readable_test_name(test_name: str) -> str:
    base, sep, param = test_name.partition("[")
    words = base.removeprefix("test_").replace("_", " ").strip()
    return f"{words} [{param}" if sep else words


def _check_review(exercise: Exercise, work_dir: Path) -> CheckResult:
    flaws = tomllib.loads((exercise.path / "flaws.toml").read_text())["flaw"]
    answer, error = _read_answer(work_dir / "answer.toml")
    if error:
        return CheckResult(False, error)
    findings = answer.get("finding", [])
    if not isinstance(findings, list) or not all(isinstance(f, dict) for f in findings):
        return CheckResult(False, "answer.toml: write each finding under a [[finding]] heading")

    found, vague, stray = set(), [], []
    for finding in findings:
        hits = [i for i, flaw in enumerate(flaws) if _hits(finding, flaw)]
        if not hits:
            stray.append(_where(finding))
        elif len(str(finding.get("why", "")).strip()) < MIN_REASON_CHARS:
            vague.append(_where(finding))
        else:
            found.update(hits)

    details = [f"Found: {flaws[i]['title']}. {flaws[i]['why']}" for i in sorted(found)]
    if vague:
        places = ", ".join(vague)
        details.append(
            f"{len(vague)} finding(s) are in the right place but don't say why it is wrong"
            f" ({places})."
        )
    if stray:
        places = ", ".join(stray)
        details.append(
            f"{len(stray)} finding(s) don't match a planted flaw ({places})."
            f" {MAX_STRAY_FINDINGS} allowed."
        )
    passed = len(found) == len(flaws) and len(stray) <= MAX_STRAY_FINDINGS
    return CheckResult(passed, f"{len(found)} of {len(flaws)} flaws found", details=details)


def _where(finding: dict) -> str:
    file = finding.get("file") or "?"
    line = finding.get("line")
    return f"{file}:{'?' if line is None else line}"


def _hits(finding: dict, flaw: dict) -> bool:
    line = finding.get("line")
    return (
        finding.get("file") == flaw["file"]
        and isinstance(line, int)
        and flaw["start"] <= line <= flaw["end"]
    )


def _check_design(exercise: Exercise, work_dir: Path) -> CheckResult:
    rubric = tomllib.loads((exercise.path / "rubric.toml").read_text())
    words = design_words(work_dir)
    if words < rubric["min_words"]:
        return CheckResult(False, f"design.md has {words} words, aim for {rubric['min_words']}")
    answer, error = _read_answer(work_dir / "grades.toml")
    if error:
        return CheckResult(False, error)
    grades = answer.get("grades", {})
    if not isinstance(grades, dict):
        return CheckResult(False, "grades.toml: write grades under a [grades] heading")
    graded = [c for c in rubric["criterion"] if grades.get(c["id"]) in GRADES]
    details = [
        f"{grades[c['id']]}: {c['text']}"
        + ("" if grades[c["id"]] == "met" else f" {c['look_for']}")
        for c in graded
    ]
    details += [
        f"Not graded yet: {c['id']}. {c['text']}" for c in rubric["criterion"] if c not in graded
    ]
    known = {c["id"] for c in rubric["criterion"]}
    details += [f"There is no criterion called {name}" for name in grades if name not in known]
    if len(graded) < len(known):
        details.append(f"In grades.toml, give each one a grade: {', '.join(GRADES)}")
    total = len(known)
    return CheckResult(
        len(graded) == total, f"{len(graded)} of {total} criteria graded", details=details
    )


def design_words(work_dir: Path) -> int:
    """Words the learner wrote in design.md, ignoring headings and HTML comments."""
    file = work_dir / "design.md"
    if not file.is_file():
        return 0
    words, in_comment = 0, False
    for line in file.read_text().splitlines():
        if line.lstrip().startswith("<!--"):
            in_comment = True
        if not in_comment and not line.startswith("#"):
            words += len(line.split())
        if "-->" in line:
            in_comment = False
    return words


def _read_answer(file: Path) -> tuple[dict, str]:
    if not file.is_file():
        return {}, f"{file.name} is missing"
    try:
        return tomllib.loads(file.read_text()), ""
    except tomllib.TOMLDecodeError as e:
        return {}, f"{file.name} is not valid TOML: {e}"
