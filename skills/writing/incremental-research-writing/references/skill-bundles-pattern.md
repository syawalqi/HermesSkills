# Skill Bundles — Group Skills Under a Single Slash Command

Skill bundles group several skills under one slash command. When you run `/<bundle-name>`, every skill listed in the bundle loads at once.

Bundles live in `~/.hermes/skill-bundles/<slug>.yaml`.

## Quick Start

```bash
# Create a bundle
hermes bundles create deep-study \
  --skill deep-research \
  --skill incremental-research-writing \
  -d "Deep research + incremental writing for comprehensive guides"

# List all bundles
hermes bundles list

# Inspect a bundle
hermes bundles show deep-study
```

## YAML Format

```yaml
name: deep-study
description: "Deep research + incremental writing pipeline."
skills:
  - deep-research
  - incremental-research-writing
instruction: |
  You are writing a comprehensive, multi-chapter study guide.
  First, decompose the topic into chapters using the incremental-research-writing skill.
  For each chapter, use the deep-research skill approach: parallel sub-agents, gap analysis, counter-search.
  Write one chapter at a time, saving each to a file before starting the next.
```

## Manually Creating a Bundle

Create `~/.hermes/skill-bundles/<slug>.yaml` with the above format. Then run `hermes bundles reload` to pick it up.

## Using a Bundle in a Session

Once created, type `/<bundle-name>` in any chat session (CLI, Telegram, Discord, etc.).

Example:
```
/deep-study study Python for data science
```

The agent receives all skills loaded into one user message, with the text after the slash command as the user instruction.

## Behavior

- **Bundles take precedence over individual skills** when slugs collide
- **Missing skills are skipped, not fatal** — the bundle still loads what resolves
- **Bundles work in every surface** — CLI, TUI, dashboard, and gateway platforms
- **Bundles do not invalidate prompt cache** — they generate a fresh user message

## CLI Management Commands

| Command | Purpose |
|---------|---------|
| `hermes bundles list` | List all installed bundles |
| `hermes bundles show <name>` | Inspect one bundle |
| `hermes bundles create <name> --skill X --skill Y` | Create a bundle |
| `hermes bundles create <name> --skill X --force` | Overwrite existing |
| `hermes bundles delete <name>` | Delete a bundle |
| `hermes bundles reload` | Re-scan ~/.hermes/skill-bundles/ |
| `/bundles` (in chat) | List bundles during a session |

## Proven Bundles

### `deep-study`
Combines `deep-research` + `incremental-research-writing`. Used to produce the Docker Literature (10 chapters, 196KB) and Python Literature (10 chapters, 116KB) in a single session. Each chapter was researched via parallel sub-agents, then written incrementally.

```bash
hermes bundles create deep-study \
  --skill deep-research \
  --skill incremental-research-writing \
  -d "Deep research + incremental writing pipeline"
```
