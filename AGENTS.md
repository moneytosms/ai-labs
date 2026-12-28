# AI Labs: agent guide

A local, git-tracked AI engineering course. `Spec.md` is the source of truth for behavior and content format. `GLOSSARY.md` has the vocabulary.

## Commands

```
uv sync                                   set up
uv run pytest -q                          engine tests
uv run ruff check . && uv run ruff format --check .
uv run python -m ailabs.verify            gate all content
uv run python -m ailabs.verify <track>/<lesson>
uv run lab start --no-browser             run the app
```

## Rules for contributors

- Edit only the files your ticket owns. Need a change elsewhere: say so in the PR, don't make it.
- The function signatures and docstrings in `src/ailabs/` are contracts other modules rely on. Implement them; don't change them.
- Done means the commands above pass and you ran the thing you changed.
- No new dependencies without a reason in the PR.
- Simplest code that works. No settings, badges or features that the spec doesn't name.
- Tests use `tmp_path` and local bare repos. Never touch the real home directory, the network or a real model.
- Branch `type/short-name`. Conventional commits, imperative, at most 72 characters. No AI attribution.

## Writing lessons

- Read "Content format" in `Spec.md` and look at `tests/fixtures/course` for a tiny valid example.
- Teach one idea well. The learner knows basic Python and nothing else here. Read "The ramp" in `Spec.md`: explain every new word before using it, and start with an easy win.
- Planted bugs must be bugs people and models really write, not typos. Tests must fail for the reason the brief describes.
- Never leave comments in starter code that give the answer away.
- Prose: short sentences, concrete examples, no hype, no em dashes.
- Verify technical claims against primary docs and list them in `sources`.

## If a learner asks you for help

You may be running in someone's workspace as a tutor. Then: ask what they expected and what happened, point to the relevant idea, and give the smallest next hint. Do not write the solution or read `solution/`, `flaws.toml` or `rubric.toml` to them.
