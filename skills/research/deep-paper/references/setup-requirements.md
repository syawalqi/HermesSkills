# Deep Paper: Setup Requirements

## Required Hermes Profiles

The deep-paper skill uses the same three profiles as deep-study:

| Profile | Tools | Purpose |
|---------|-------|---------|
| `researcher` | terminal, file, web, browser, delegation | Phase 1 lit review + Phase 2 section research |
| `writer` | terminal, file | Section writing + Phase 3 compiler |
| `reviewer` | terminal, file, web | Quality gates |

### Profile Creation

```bash
hermes profile create researcher
hermes profile create writer
hermes profile create reviewer
```

### Profile Configs

See SKILL.md Worker Profiles section for exact config YAML.

### API Keys

Each profile needs its own `.env`:

```bash
echo 'OPENCODE_API_KEY=*** > ~/.hermes/profiles/researcher/.env
echo 'OPENCODE_API_KEY=*** > ~/.hermes/profiles/writer/.env
echo 'OPENCODE_API_KEY=*** > ~/.hermes/profiles/reviewer/.env
```

### Delegation Config (Researcher Only)

The researcher profile MUST have delegation config with max_concurrent_children: 10.
Without it, the researcher defaults to 3 concurrent delegate_task workers.

## Workspace Structure

Created automatically by the runner script, but should look like:

```
/root/research-paper/{slug}/
├── research/
│   └── lit-review/          ← Subagent raw outputs
├── findings/
│   ├── lit-review.md        ← Consolidated lit review
│   └── references.bib       ← BibTeX citations
├── sections/
│   ├── 01-methodology.md
│   ├── 02-results.md
│   ├── 03-discussion.md
│   ├── 04-conclusion.md
│   └── 05-introduction.md
├── paper/
│   └── final-paper.md       ← Compiler output
├── study-state.json
└── sections.json
```

## Gateway Kanban Config

The Hermes gateway must have kanban dispatch enabled:

```yaml
kanban:
  dispatch_in_gateway: true
  dispatch_interval_seconds: 60
  orchestrator_profile: initiator
```

## Compiler max_turns

The writer profile needs max_turns: 30 (not 10) because the compiler reads ALL
sections in one session. Standard deep-study writer config (max_turns: 10) will
time out during compilation.

From writer config.yaml:
```yaml
agent:
  max_turns: 30    # ← Higher than study writer because compiler reads all sections
```
