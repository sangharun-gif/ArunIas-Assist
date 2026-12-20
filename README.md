# AI Agent Kolaborasi

A portable command-line AI agent. It picks a matching skill from a local corpus, adds the skill text to the prompt, and sends the task through a free-provider fallback chain.

## Features

- Skill routing over local `SKILL.md` files. Token/IDF by default, optional hybrid embeddings.
- Provider fallback from `fallback.yaml`. Free keyed sources first, then keyless sources, cloud, and local.
- Response cache, cost tracking, monthly budget, and per-source circuit breakers.
- Quorum mode: ask three sources and compare answers.
- Run log and JSON run analysis.

## Requirements

- Python 3.10 or newer. Tested with 3.12.
- macOS or Linux.
- Provider keys are optional. Keyless sources work without keys.

`torch` and `sentence-transformers` are only needed for hybrid routing. Hybrid routing is off by default.

## Setup

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Copy the environment template:

```bash
cp .env.example .env
```

Fill in only the keys you have. The app reads `.env` at startup.

## Configuration

| File | Purpose |
| --- | --- |
| `sources.json` | Provider definitions and key names. Validated at startup. |
| `fallback.yaml` | Provider order and scores: cost, capability, speed. |
| `.env` | API keys. Never commit this file. |
| `skills/` | Skill corpus. One folder per skill, each with `SKILL.md`. |

Environment variables:

| Variable | Default | Purpose |
| --- | --- | --- |
| `SKILLS_DIR` | `skills/` | Skill corpus folder. |
| `ENABLE_EMBEDDINGS` | `0` | Set to `1` for hybrid routing. |
| `EMBED_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Embedding model. |
| `EMBED_CACHE_DIR` | `.cache/embeddings` | Embedding cache folder. |

Hybrid routing is off by default. Labeled eval: token-only Hit@1 is 1.0000, hybrid is 0.9792. Hybrid also adds about 21.6 seconds to the first scan.

## Skills

Each skill is a folder under `skills/` with a `SKILL.md` file:

```
skills/
  my-skill/
    SKILL.md
```

`SKILL.md` starts with YAML frontmatter:

```yaml
---
name: my-skill
description: One line that says when to use this skill.
tags: [example, demo]
---
```

The router scores the full file body. The top match is added to the prompt as context.

## Usage

```bash
python main.py "Summarize this text: ..."
python main.py --skills          # list skills
python main.py --scan            # list free models
python main.py --bench           # provider benchmark
python main.py --quorum "task"   # ask three sources
python main.py --run-log         # analyze the run log
```

After `pip install -e .`, the `ai-agent` command does the same.

Outputs are saved in `outputs/`.

## Tests

```bash
PYTHONPATH=src python -m pytest -q
```

## Routing eval

The labeled eval checks that a task routes to the expected skill:

```bash
python eval_skill_routing.py
```

The self-similarity eval checks each skill description against its own body:

```bash
python eval_hit1.py
```

CI runs both in `.github/workflows/routing-eval.yml`. A first step fails fast when `skills/` is missing or empty, so the eval never reports a false result.

## Project layout

```
main.py                 CLI entry point (engine)
gui/                    Optional PyWebView desktop front-end (same engine)
src/ai_agent_kolaborasi  Core modules: skills, adapters, cache, quorum
tests/                  Unit tests (engine)
gui/tests/              Unit tests (desktop front-end)
skills/                 Skill corpus
docs/adr/               Architecture decisions
eval_skill_routing.py   Labeled routing eval
eval_hit1.py            Self-similarity eval
```

## GUI (optional)

The desktop front-end lives in `gui/`. Install its extra dependencies and run it:

```bash
pip install -e ".[gui]"
cd gui && python main.py
```

The GUI calls the same engine in `main.py`; it does not duplicate provider logic.

## macOS note

macOS adds `._*` metadata files next to real files. They are ignored by Git but can make the working tree look large. Remove them with:

```bash
find skills -name '._*' -delete
```

## License

MIT
