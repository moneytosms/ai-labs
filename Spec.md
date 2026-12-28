# AI Labs: Spec

## Goal

A course you run on your own machine to become a strong engineer in an AI-heavy world. It mixes AI engineering, software engineering (SDE), system design and forward-deployed engineering (FDE). It teaches understanding, not typing: you predict, build, debug, review and design, and your progress lives in your own git repo.

First learner: someone who knows basic Python (functions, lists, dictionaries) and nothing else in here. No HTTP, no AI, no system design. They should feel "I can do this" within the first ten minutes, and again in every lesson. Learning Python itself is out of scope.

## Why it is shaped this way

- Hosted lab sites are polished but not yours. Large open curricula have theory and code but no exercise checker. This project fills that gap: local, git-tracked, automatically checked.
- A [2026 randomized study](https://www.anthropic.com/research/AI-assistance-coding-skills) (52 developers, preprint) found that using AI while learning a library lowered quiz scores from about 65% to 50%, with the largest gap on debugging. So finding bugs and reviewing AI-written code are core exercise types, and theory asks for a prediction before it explains.
- [Spacing](https://www.nature.com/articles/s44159-022-00089-1) is one of the better supported study techniques in general, though evidence specific to programming is thin. So quiz questions come back on a schedule.

## Curriculum

Thirteen lessons, about an hour each, on **one path from zero** (`content/path.toml`). Small enough to finish, and each one earns its place. Adding a lesson means arguing that it beats one already here.

| Stage | What you can do after it |
|---|---|
| 1. Find your feet | Use the labs, say how a model writes text, call a service and handle its errors |
| 2. Build an assistant | Build one that remembers, looks things up and uses tools |
| 3. Make it trustworthy | Test it, review the code behind it, measure its answers |
| 4. Run it for real | Size it, keep it up, keep it safe, and scope one for a customer |

One story runs through all of it: **Spoke**, a chain of 40 bike repair shops that wants an assistant for its mechanics and front desk. Each lesson solves one real problem Spoke has. Every lesson also opens with a short warm-up, not listed in the table. Exercises stand alone, so anyone with the background can skip ahead.

| Lesson | The idea | Exercises |
|---|---|---|
| `start-here/01-your-first-lab` | Read, change, check, read the error, try again | build, debug |
| `start-here/02-how-models-write` | A model picks the next word again and again; it does not look things up | build, build |
| `start-here/03-talking-to-services` | Programs ask each other for things over HTTP, and the answer can be "no" | build, debug |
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
  assets/<name>.scene.json                  hand-drawn visuals
  assets/icons/<name>.svg                   lesson's own illustrations, optional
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
needs = ["start-here/03-talking-to-services"]
sources = ["https://..."]

[[term]]
name = "token"
meaning = "A chunk of text, often part of a word. Models read and write in these."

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

A scene is a hand-drawn diagram in the style of Excalidraw and draw.io. It is either **animated**, playing step by step like someone sketching while they explain, or a **still** figure. Place it with a line on its own, in `theory.md` or in a `brief.md`: `[[scene: agent-loop]]`.

Every lesson has at least 3 in its theory, and at least one is animated. A reader who only looks at the visuals and captions should still get the idea.

- **Animate** what happens over time: a request, a retry, a queue filling, a breaker opening.
- **Draw a still** for what has structure: an architecture, a comparison, where a budget goes, the parts of a request, a decision.
- Put each visual right beside the text it explains, then cut the words it replaced. Not a list in boxes, and never decoration.
- **Every visual must teach something its text cannot.** Name the one question it answers. If it only repeats the sentence beside it as icon, arrow, icon, deepen it or cut it. Four ways to give it substance:
  - Show the real thing moving: the actual message, row, number or error on the arrow or in the node, not "data" or "request".
  - Show state changing: use `label` steps so a counter climbs, a list grows, a meter fills, a balance goes wrong.
  - Show the cause: the exact point where it breaks and what follows, or the same input with and without the fix.
  - Show the inside: what one part does with what it receives, not only that it exists.
- Each lesson has one **main visual**, animated, usually 5 to 8 steps, that follows one concrete example with real values from start to finish, including what goes wrong. The others can be smaller, but each still has a job.
- Detail builds up. Start with the few parts the reader knows and add one thing per step, so the last frame is rich and no step is crowded. Every number agrees with the text and the exercise.
- Briefs get one when a picture makes the task clearer, such as the data flow around the function to write. It must not give the answer away.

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

- A still has no `steps` and a `caption` of up to 180 characters instead.
- Shapes: box, ellipse, diamond (decision), cylinder (storage), note (sticky note), text, person, cloud (someone else's service), document, frame (a dashed boundary that may hold other nodes below its label), meter (a bar filled to `value`, 0 to 1, for shares and limits). Colors: ink, blue, green, red, orange, teal. Red means something failed, green means it worked; label it too, never color alone.
- **Use pictures first.** `{"shape": "icon", "icon": "robot", ...}` places a hand-drawn illustration with its label underneath. Draw the real thing (a mechanic, a manual, a server on fire, a queue of bikes) and keep plain shapes for what has no picture. A visual made only of boxes and cylinders is not done.
- The library is the `ICONS` list in `scenes.py`. If your lesson needs something that isn't there, draw it: `assets/icons/<name>.svg`, viewBox `0 0 100 100`, only `<path>` elements with a simple bold outline, back to front. `fill="currentColor"` on a path means it gets the node's color as a sketched fill; every path gets an ink outline. The player adds the wobble, so draw it clean.
- `show`: elements that first appear at this step, drawn on stroke by stroke, and then stay. Anything never listed in a `show` is there from the start.
- `highlight`: emphasized for this step only. `flow`: a dot travels along these edges. `label`: replaces a node's text from this step on.
- `bend`: curves an edge sideways by that many pixels. Give a request and its reply the same positive bend and they curve apart.
- 3 to 8 steps, at most 900x560. The gate checks that labels fit, nothing overlaps and no edge crosses a node.
- The captions alone must tell the story: `lab read` prints them, and screen readers get them.

### The gate


`uv run python -m ailabs.verify [lesson-id]` must pass before any lesson merges. For every exercise: the starter alone fails its check, and starter plus solution passes. It also checks structure: at least 3 quiz questions, 3 to 7 terms, a warm-up first, nothing needed before it is taught, a predict block, enough valid scenes and every exercise placed in the theory, 3 hints on build and debug exercises, valid flaw lines.

### The ramp

Nobody should meet an idea before it has been explained.

- `needs` in `lesson.toml` lists the lessons this one builds on. They must come earlier on the path. Anything else the reader must know gets explained here.
- 3 to 7 `[[term]]` entries (`name`, `meaning`) explain the lesson's new words in one plain sentence each. The meaning shows beside the word's first use in the theory, so the theory must explain the word right there. Use something familiar: "a token is a chunk of text, often part of a word".
- Order inside a lesson: a problem anyone can picture, the simplest version of the idea, the warm-up, then one complication at a time. Each paragraph may use only words already explained.
- The first exercise is a **warm-up**: one tiny function or fix, 10 minutes at most, almost impossible to fail, and really part of the topic. Then one step up at a time. If a later exercise needs two new ideas, teach and practice them separately.
- Show the smallest working code before asking for any. Say what the reader will see when it works.
- Tone: a patient colleague at the next desk. Never "simply", "just" or "obviously".

### Theory rules

- Written originally. Link to sources, never copy them.
- 500 to 2200 words, counting code. Starts from a concrete problem at Spoke, not a definition.
- Lab first: each exercise appears where the reader is ready for it, as a line on its own: `[[exercise: slug]]`. Never put all of them at the end. Every exercise in `lesson.toml` appears exactly once.
- At least one predict block before the explanation it relates to:

  ```html
  <details class="predict"><summary>Predict: what happens if ...?</summary>

  The answer, in markdown.

  </details>
  ```
- Has a `## Where it breaks` section with real failure modes.

A fence opened with ```` ```python run ```` is a runnable block: the reader edits the code and runs it, and the output shows under it. It runs in the browser with Pyodide on the web app and on the static site. Pyodide loads on the first Run click, each Run starts with fresh globals, and a run over 10 seconds is stopped. Every such block must run cleanly on its own; the gate checks this with the normal interpreter. Keep each one short and self-contained. Use plain ```` ```python ```` for code that should not run.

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

The site has a plain whiteboard look: `#fcfdfc` background, `#22282a` ink, `#525b5e` muted text, `#e0e6e3` hairlines, and no gradients or drop shadows. Four marker colors act as pens: green `#1b7a55` (exercises, run, done), blue `#1f6b96` (terms, links), red `#bf3f2b` (predict, wrong answers), and black ink (quiz and rules).

All fonts are self-hosted in `static/`: `Atkinson Hyperlegible Next` (`20px`, line-height `1.65`) for reading, `Nunito` 800 for headings, `Atkinson Hyperlegible Mono` for code, and `Excalifont` (18px or larger) only for short marker notes and drawings.

Light mode is the default, ignoring the system preference. Dark mode uses a blackboard palette (`#1e2422` background with chalk-toned markers) and turns on only after the user clicks the theme toggle.

Diagrams sit directly on the page at full content width with captions in the body font and controls underneath; on narrow screens they start at the left edge and scroll sideways only when needed. Every scene has an Expand button that opens a full-viewport overlay with Escape to close and focus restoration.

On desktop, lesson pages use a reading column (`740px`) plus a side column for blue margin notes aligned with the paragraph where each term first appears. Code, runnable Python blocks, diagrams, exercises, recap sticky notes, and the quiz span both columns. Motion explains or responds and respects reduced motion.

### Web app

| Page | Shows |
|---|---|
| `/setup` | left-aligned workspace setup with two drawn choice frames (start fresh or existing repo), inline URL error under the URL field, green Save button |
| `/` | full-width left-aligned hero, status line, and stage sections with unboxed lesson rows (number, two-color drawn icon, title, summary, marker note for start/current lesson, drawn tick when done) |
| `/lesson/<id>` | docked left sidebar, title and summary, inline term marks with margin notes, theory with compact single-row exercise frames, runnable Python blocks, predict questions, up to 5 flip sticky notes, numbered quiz with drawn circles, prev/next links |
| `/exercise/<id>` | docked left sidebar, brief, sticky green-framed work panel (path, editor button, Check, compact verdict, hints), full-width error panel under the brief on failed checks; line-numbered findings for review; writing area and grading rows for design |
| `/review` | left-aligned due quiz questions with singular/plural count wording |

From `1100px` up, lesson and exercise pages keep a `290px` left sidebar open by default (toggled from the top bar and saved in `localStorage`). Below `1100px`, the same toggle opens it as an overlay drawer. The current lesson expands in page order with capitalized kind labels (`Build`, `Debug`, `Review`, `Design`) and a single `Quiz` row.

`python -m ailabs.web.site` publishes the same pages to GitHub Pages as plain files: theory, scenes, quizzes, briefs, starter code, and hints. No solutions and no exercise checks. `python run` blocks run in the browser with Pyodide on both the local app and the static site (loading from `cdn.jsdelivr.net` only after Run is pressed). Done marks stay in `localStorage` (`ai-labs-done`).

Nothing is locked: the path suggests an order and never blocks. Game feel stops at completion ticks and the streak.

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

1. **Engine and the thirteen lessons** (current).
2. In-app AI tutor that hints and never hands over answers; LLM grading for design exercises.

## Out of scope

Hosted accounts, Docker, a built-in code editor, programming basics, model training at scale.
