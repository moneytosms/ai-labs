# AI Labs

AI Labs is a local course for learning AI engineering, software engineering, system design, and forward-deployed engineering. You read lessons, build and fix small exercises in your own editor, check them offline, and keep your progress in your own git repo.

It is written for someone who can write basic Python (functions, lists, dictionaries). Nothing else is assumed: no HTTP, no AI, and no system design.

![A lesson page showing the sidebar outline, brush-underlined heading, inline term mark, and margin note](docs/lesson.png)

Read it online: <https://moneytosms.github.io/ai-labs/> (read lessons, run the Python examples in the browser, and take quizzes; writing and checking exercises runs on your machine).

## What a lesson is like

Each lesson focuses on one idea and follows Spoke, a fictional chain of 40 bike repair shops. You read a short section, make a prediction before seeing the explanation, and step through hand-drawn diagrams. Exercises sit inline right where you need them: build, debug, review, or design. When you open one, `lab` copies its starter files into your workspace. You edit them in your own editor, run the check, and finish with a short quiz whose questions return later on a schedule.

## Install and start

You need Python 3.11+, git, and [uv](https://docs.astral.sh/uv/).

Install the `lab` command globally:

```sh
uv tool install git+https://github.com/moneytosms/ai-labs
lab start
```

Or run it from a clone of this repo:

```sh
git clone https://github.com/moneytosms/ai-labs.git
cd ai-labs
uv sync
uv run lab start
```

`lab start` opens the web app on `http://127.0.0.1:4242`. On first run, it asks you to start a fresh workspace or point at an existing git repo.

If you prefer the terminal:

```sh
lab init
lab list
lab next
lab doctor
```

## The path

`content/path.toml` defines four stages:

1. **Find your feet** - How the labs work, how a model writes, and how programs talk to each other.
   - `start-here/01-your-first-lab`
   - `start-here/02-how-models-write`
   - `start-here/03-talking-to-services`
2. **Build an assistant** - Give a model a memory, the right facts, and tools it can use.
   - `ai-engineering/01-llm-call`
   - `ai-engineering/02-retrieval`
   - `ai-engineering/03-agent-loop`
3. **Make it trustworthy** - Prove that it works, and spot what is wrong with code that looks right.
   - `software-engineering/02-tests-that-catch`
   - `software-engineering/01-reading-ai-code`
   - `ai-engineering/04-evals`
4. **Run it for real** - Handle crowds, outages, hostile input and a real customer.
   - `system-design/01-capacity-and-cost`
   - `system-design/02-designing-for-failure`
   - `forward-deployed/02-untrusted-input`
   - `forward-deployed/01-scoping`

## Your workspace and syncing

Your work lives in a separate git repo (default: `~/ai-labs-workspace`). Progress is stored as an append-only `progress.jsonl` log with union merge so two machines can append without conflicts. Changes are committed automatically and pushed when an exercise passes, when you run `lab save`, or when the app stops. Files that look like they contain an API key are skipped and not committed.

To create a private GitHub repo (requires `gh` and `gh auth login`):

```sh
lab init --github my-ai-labs
```

To continue on another machine:

```sh
lab init --repo <your-repo-url>
```

On a machine without a screen, pass `--no-browser` and forward the port over SSH:

```sh
lab start --no-browser
# From your laptop:
ssh -L 4242:127.0.0.1:4242 <user>@<host>
```

Every `lab` command (`read`, `open`, `check`, `hint`, `reset`, `run`, `quiz`, `save`) also works directly over SSH.

## Using a model

Checks run offline and need no model or API key. To run an exercise's `main.py` against a live model with `lab run`, AI Labs uses an OpenAI-compatible endpoint. The default is local Ollama (`http://localhost:11434/v1`, model `llama3.2`).

To point at another endpoint or set a key:

```sh
lab config --base-url <url> --model <model> --api-key
```

`--api-key` prompts without echoing and stores settings in `~/.config/ai-labs/config.toml` (or `$AILABS_CONFIG_DIR/config.toml`). You can also override settings with `LAB_BASE_URL`, `LAB_MODEL`, and `LAB_API_KEY`.

## Where answers live

Exercise solutions and hints are plain files inside this repository (`content/<track>/<lesson>/exercises/<slug>/solution/` and `hints` in `lesson.toml`). Look at them only when you want to.

## Contributing

Read [Spec.md](Spec.md) for the design and content format, and [AGENTS.md](AGENTS.md) for contributor rules and commands.

License: [MIT](LICENSE).
