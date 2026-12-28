# AI Labs: Spec

## Goal

A course you run on your own machine to become a strong engineer in an AI-heavy world. It mixes AI engineering, software engineering (SDE), system design and forward-deployed engineering (FDE). It teaches understanding, not typing: you predict, build, debug, review and design, and your progress lives in your own git repo.

First learner: someone who can already code and is new to AI engineering. Programming basics are out of scope.

## Why it is shaped this way

- Hosted lab sites are polished but not yours. Large open curricula have theory and code but no exercise checker. This project fills that gap: local, git-tracked, automatically checked.
- A [2026 randomized study](https://www.anthropic.com/research/AI-assistance-coding-skills) (52 developers, preprint) found that using AI while learning a library lowered quiz scores from about 65% to 50%, with the largest gap on debugging. So finding bugs and reviewing AI-written code are core exercise types, and theory asks for a prediction before it explains.
- [Spacing](https://www.nature.com/articles/s44159-022-00089-1) is one of the better supported study techniques in general, though evidence specific to programming is thin. So quiz questions come back on a schedule.

## Curriculum

Ten lessons, about an hour each. Small enough to finish, and each one earns its place. Adding a lesson means arguing that it beats one already here.

One story runs through all of it: **Spoke**, a chain of 40 bike repair shops that wants an assistant for its mechanics and front desk. Each lesson solves one real problem Spoke has. Exercises stand alone, so lessons can be done in any order.

| Lesson | The idea | Exercises |
|---|---|---|
| `ai-engineering/01-llm-call` | A model call is a stateless HTTP request that can fail in several ways | build, debug |
| `ai-engineering/02-retrieval` | Answers are only as good as what you retrieved; measure retrieval alone | build, debug |
| `ai-engineering/03-agent-loop` | An agent is a loop with tools, limits and validation | build, review |
| `ai-engineering/04-evals` | If you can't measure it, you can't change it safely | build, debug |
| `software-engineering/01-reading-ai-code` | Review code by its assumptions, not its style | review, debug |
| `software-engineering/02-tests-that-catch` | A test is worth the bugs it would catch | build, review |
| `system-design/01-capacity-and-cost` | Estimate before you build: concurrency, tokens, money | build, design |
| `system-design/02-designing-for-failure` | Timeouts, retries, idempotency and fallbacks work as one design | debug, design |
| `forward-deployed/01-scoping` | Turn "we want AI" into one measurable slice | build, design |
| `forward-deployed/02-untrusted-input` | Customer data is messy and sometimes hostile; code enforces limits, prompts don't | build, review |

## Learner flow

1. Install: `uv tool install git+https://github.com/moneytosms/ai-labs`, or clone and use `uv run lab`.
2. `lab start` opens the web app. On first run it asks for a workspace: start fresh, or point to an existing git repo (URL or path).
3. Pick a lesson. Read a little, predict, then do the exercise that sits right there in the text. The quiz closes the lesson.
4. Open an exercise. The app creates the files in the workspace; the learner edits them in their own editor.
5. Check it, in the browser or with `lab check`. Passing unlocks the next suggestion on the skill map.
6. Saves are committed automatically. Commits are pushed when an exercise passes, on `lab save`, and when the app stops.
7. On another machine: install, point at the same repo, continue.

Headless: everything except reading comfort works from the CLI over SSH. `lab start --no-browser` serves without opening a window.

## Concepts

See `GLOSSARY.md`. Track > Lesson > Exercise. Each exercise has a Check. The learner's repo is the Workspace.

## Content format

All content is plain files under `content/`. A lesson owns its folder and nothing else, so lessons can be written in parallel.

```
content/<track>/track.toml                  id, title, summary, order
content/<track>/<NN-slug>/
  lesson.toml                               metadata, quiz, exercise list
  theory.md
  assets/<name>.scene.json                  animated diagrams
  exercises/<slug>/
    brief.md                                what to do and why
    starter/                                copied into the workspace
    solution/                               files laid over starter; must pass
    tests/test_*.py                         build and debug only
    flaws.toml                              review only
    rubric.toml                             design only
```

`lesson.toml`:

```toml
title = "An LLM call is just HTTP"
summary = "One sentence."
minutes = 45
objectives = ["Verb-first, checkable outcome"]
sources = ["https://..."]

[[quiz]]
id = "stateless"                # unique in the lesson, never reused
prompt = "..."
options = ["...", "...", "..."]
answer = 1                      # zero-based
why = "Explains the right answer and the tempting wrong one."

[[exercise]]
slug = "build-chat"
kind = "build"                  # build | debug | review | design
title = "..."
minutes = 15
hints = ["Nudge", "Stronger nudge", "Nearly the answer"]
```

### Exercise kinds

| Kind | Learner does | Check passes when |
|---|---|---|
| build | implements stubs in `starter/` | tests pass |
| debug | fixes realistic code with planted bugs | tests pass |
| review | reads flawed code without running it, records findings in `answer.toml` | every flaw has a finding on one of its lines with a reason, and at most 2 findings match nothing |
| design | writes `design.md`, then grades it in `grades.toml` | the design has at least `min_words` words and every rubric criterion is graded |

`flaws.toml`: `[[flaw]]` with `file`, `start`, `end` (1-based, inclusive), `title`, `why`.
`answer.toml`: `[[finding]]` with `file`, `line`, `why` (at least 15 characters).
`rubric.toml`: `min_words`, then `[[criterion]]` with `id`, `text`, `look_for`.
`grades.toml`: a `[grades]` table of `criterion-id = "met" | "partial" | "missed"`.

The model answer for a design is `solution/design.md`. It is shown only after the learner's design reaches `min_words`.

### Scenes

A scene is a hand-drawn diagram that plays step by step, like someone sketching on a whiteboard while explaining. Place it with a line on its own: `[[scene: agent-loop]]`. Every lesson has at least one, showing the mechanism that words explain badly. Show something happening (a request, a retry, a queue filling), not a list in boxes.

`assets/agent-loop.scene.json`:

```json
{
  "title": "What the diagram shows, in one phrase",
  "width": 800, "height": 400,
  "nodes": [
    {"id": "app", "shape": "box", "x": 40, "y": 150, "w": 160, "h": 80, "label": "Your code", "color": "blue"}
  ],
  "edges": [
    {"id": "ask", "from": "app", "to": "model", "label": "messages", "bend": 30, "dashed": false}
  ],
  "steps": [
    {"say": "Caption, one or two short sentences.", "show": ["ask"], "highlight": ["model"], "flow": ["ask"], "label": {"app": "Your code\n3 messages"}}
  ]
}
```

- Shapes: box, ellipse, diamond (decision), cylinder (storage), note (sticky note), text. Colors: ink, blue, green, red, orange, teal. Red means something failed, green means it worked; label it too, never color alone.
- `show`: elements that first appear at this step, drawn on stroke by stroke, and then stay. Anything never listed in a `show` is there from the start.
- `highlight`: emphasized for this step only. `flow`: a dot travels along these edges. `label`: replaces a node's text from this step on.
- `bend`: curves an edge sideways by that many pixels. Give a request and its reply the same positive bend and they curve apart.
- 3 to 8 steps, at most 900x560. The gate checks that labels fit, nothing overlaps and no edge crosses a node.
- The captions alone must tell the story: `lab read` prints them, and screen readers get them.

### The gate


`uv run python -m ailabs.verify [lesson-id]` must pass before any lesson merges. For every exercise: the starter alone fails its check, and starter plus solution passes. It also checks structure: at least 3 quiz questions, a predict block, a valid scene and every exercise placed in the theory, 3 hints on build and debug exercises, valid flaw lines.

### Theory rules

- Written originally. Link to sources, never copy them.
- 500 to 1100 words. Starts from a concrete problem at Spoke, not a definition.
- Lab first: each exercise appears where the reader is ready for it, as a line on its own: `[[exercise: slug]]`. Never put all of them at the end. Every exercise in `lesson.toml` appears exactly once.
- At least one predict block before the explanation it relates to:

  ```html
  <details class="predict"><summary>Predict: what happens if ...?</summary>

  The answer, in markdown.

  </details>
  ```
- Has a `## Where it breaks` section with real failure modes.

## Engine

Python 3.11+, one package `ailabs` in `src/`, installed with uv. FastAPI, Jinja and plain JS with no frontend build step.

| Module | Job |
|---|---|
| `course.py` | loads content into dataclasses |
| `scenes.py` | loads and validates scenes |
| `checks.py` | runs a Check, returns a `CheckResult` |
| `verify.py` | the gate |
| `config.py` | settings and model endpoint |
| `workspace.py` | the learner's repo: files and event log |
| `progress.py` | pure functions over events: passed, streak, due reviews, next |
| `sync.py` | commit, pull, push, autosave |
| `cli.py` | the `lab` command |
| `web/` | the web app |

### CLI

Exercise and lesson arguments accept a full id or any unique part of one. Exit code 0 means success or a passed check, 1 means not.

| Command | Does |
|---|---|
| `lab start [--port N] [--no-browser]` | run the web app; `--no-browser` also prints the `ssh -L` line |
| `lab init [PATH] [--repo URL] [--github NAME]` | set up a workspace: new, from an existing repo, or new with a private GitHub repo |
| `lab list` | tracks, lessons and exercises with their state |
| `lab next` | the suggested exercise |
| `lab read LESSON` | theory as plain text |
| `lab open EXERCISE` | create the files, print the brief and the path |
| `lab check EXERCISE` | run the check, record it, push on pass |
| `lab hint EXERCISE [N]` | show hint N, default 1 |
| `lab reset EXERCISE` | restore the starter, keeping the old files |
| `lab run EXERCISE` | run its `main.py` with the model endpoint set |
| `lab quiz [LESSON]` | a lesson's quiz, or due questions when omitted |
| `lab save` | commit and push now |
| `lab config [--base-url U] [--model M] [--api-key]` | show or change settings; the key is prompted for, never an argument, never printed |
| `lab doctor` | check git, workspace, remote and model endpoint |

### Look

A whiteboard, in the spirit of Excalidraw and draw.io: dotted-grid canvas, wobbly hand-drawn strokes, sketched arrows, sticky notes. The home page is one big board with each track as a sketched flow of connected nodes. The sketch style is for diagrams, the map, exercise cards, headings and small accents. Long text and code stay in clean, readable type.

Motion explains or responds, never decorates: scenes play, strokes draw themselves on, a node gets scribbled in when you pass. Everything respects reduced motion.

### Web app

| Page | Shows |
|---|---|
| `/setup` | first run: start fresh, or use an existing repo |
| `/` | skill map of all tracks, the next exercise, streak, due questions |
| `/lesson/<id>` | theory with exercise cards placed inline, then the quiz |
| `/exercise/<id>` | brief, file path, open in editor, check, hints one at a time; for review a line-numbered code view to mark findings; for design the text and grading |
| `/review` | due questions |

Nothing is locked: the map suggests an order and never blocks. Game feel stops at the map, completion states and the streak.

### Workspace

```
<workspace>/
  <track>/<lesson>/<exercise>/...     learner files
  progress.jsonl                      append-only events, one JSON object per line
  .gitattributes                      progress.jsonl merge=union
  .gitignore                          .env, __pycache__
```

Progress is derived from events, never stored as state. Union merge means two machines can both append without conflicts.

Events: `{"at": "<ISO UTC>", "type": "open" | "check" | "quiz", "id": "<exercise or lesson#question id>", "passed": bool}` (`passed` is absent on `open`).

### Sync rules

- Never force-push, never discard learner work. If a pull conflicts, abort it and say so plainly.
- No remote is fine: commits stay local.
- Files that look like they contain an API key are not committed, and the learner is told which file.

### Model endpoint

One OpenAI-compatible endpoint from `LAB_BASE_URL`, `LAB_API_KEY`, `LAB_MODEL` or `lab config`. The default is local Ollama. Checks always run offline with recorded or fake responses, with the key removed from the environment. `lab run` runs an exercise's `main.py` against the real endpoint.

### Safety

- Binds to 127.0.0.1 only and rejects other `Host` headers.
- Every POST needs the `X-Lab: 1` header, so other sites cannot trigger code runs.
- Checks run in a temporary copy with a timeout. This guards against accidents, not malice: it is the learner's own code on their own machine.

## Increments

1. **Engine and the ten lessons** (current).
2. In-app AI tutor that hints and never hands over answers; LLM grading for design exercises.

## Out of scope

Hosted accounts, Docker, a built-in code editor, programming basics, model training at scale.
