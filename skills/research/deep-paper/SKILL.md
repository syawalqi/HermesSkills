---
name: deep-paper
title: Deep Paper Pipeline
description: "End-to-end academic paper generation — lit review, per-section writing, compiler merge. Kanban + parallel subagents."
category: research
version: 1.0.0
tags: [deep-paper, academic, writing, research, kanban, subagent, parallel]
---

# Deep Paper Pipeline

**Architecture:** Three-phase kanban pipeline for generating academic papers.

```
PHASE 1 ──── Lit Review (1 researcher card + review gate)
                │
PHASE 2 ──── Per-section serial chain (each: research → write → review)
  Methodology
  Results
  Discussion
  Conclusion
  Introduction (written last — knows the full paper)
                │
PHASE 3 ──── Compiler: merges all sections → unified paper + Abstract + References
```

**Single-paper only:** One active board at a time. Starting a second paper abandons the first.

---

## Phase 0: Scope

Decompose the paper into sections — methodology first, results, discussion, conclusion, introduction last. Present to user for approval. If user says "just go," proceed to Phase 1.

### Pre-Flight Checklist

1. **Existing boards** — `hermes kanban boards list`. If a board with the same slug exists, confirm before deleting.
2. **Leftover watchdog crons** — `hermes cron list | grep paper-`. Remove if stale: `cronjob remove <id>`.
3. **Leftover workspace** — Check `/root/research-paper/{Paper-Slug}/`. Confirm before wiping.
4. **Profiles** — `researcher`, `writer`, `reviewer` must exist with full config (see Worker Profiles).
5. **Stale gateway board reference** — After deleting a board, gateway may recreate it. Runner script handles this idempotently.

---

## Phase 1: Initiate (Automated Runner)

**Your job stops after generating sections.json and running the script.**

### Step 1: Generate sections.json
```bash
cat > /root/research-paper/{Paper-Slug}/sections.json << 'EOF'
[
  {"num": 0, "section": "Literature Review", "type": "lit-review", "focus": "..."},
  {"num": 1, "section": "Methodology", "type": "methodology", "focus": "..."},
  {"num": 2, "section": "Results", "type": "results", "focus": "..."},
  {"num": 3, "section": "Discussion", "type": "discussion", "focus": "..."},
  {"num": 4, "section": "Conclusion", "type": "conclusion", "focus": "..."},
  {"num": 5, "section": "Introduction", "type": "introduction", "focus": "..."}
]
EOF
```

### Step 2: Run the runner script
```bash
python3 /root/.hermes/skills/research/deep-paper/scripts/deep-paper-runner.py \
  --topic "Full Paper Title" \
  --slug {Paper-Slug} \
  --workspace /root/research-paper/{Paper-Slug}/ \
  --sections-file /root/research-paper/{Paper-Slug}/sections.json \
  --deliver telegram:5306821896
```

The runner does everything in one shot: validates profiles, creates board, batch-creates all cards with parent links, sets up watchdog.

### Step 3: Step back

The kanban dispatcher polls every 60s and spawns profiles as cards become `ready`. You do NOT get involved between now and completion.

---

## Phase 2: Core Workflow

### Card Chain

```
Lit-Review Research ──► Lit-Review Review
                                │
                         ╔══════════════════════════╗
                         ║  PER-SECTION SERIAL CHAIN ║
                         ╚══════════════════════════╝
                         Section N Research ──► Section N Write ──► Section N Review
                                                                          │
                                                                    Section N+1 Research
                                                                          │
                                                                          ▼
                                                                       ...until all done
                                                                          │
                          ╔══════════════════════════╗
                          ║  PHASE 3: COMPILER       ║
                          ╚══════════════════════════╝
                         Compiler (merge + Abstract)
                              │
                         Upload + README
                              │
                         Cleanup Watchdog
```

### Phase 1 — Literature Review

The Lit Review researcher explores the full academic landscape:
- Decomposes into 5-7 sub-topics
- Delegates each sub-topic via `delegate_task(tasks=[])` batch mode
- Collects 20-40+ academic sources (journals, conference papers, authoritative books)
- Outputs `findings/lit-review.md` (consolidated) + `findings/references.bib` (BibTeX citations)
- Lit Review review gate validates source quality and count

### Phase 2 — Per-section writing (serial chain)

Each section gets its own research card that:
1. Reads `findings/lit-review.md` (the Phase 1 foundation)
2. Does 2-3 targeted web searches for section-specific sources
3. Writes to `findings/section-{type}.md`

Then a write card that produces `sections/{num}-{type}.md` with the appropriate academic structure:

| Section | Content structure |
|---------|------------------|
| **Methodology** | Research design, data collection, analysis methods, limitations |
| **Results** | Key findings, data presentation, statistical outcomes |
| **Discussion** | Interpretation, comparison with lit review, implications |
| **Conclusion** | Summary, contributions, limitations, future work |
| **Introduction** | Background, problem statement, research questions, paper outline |

Then a review card validates academic rigor.

### Phase 3 — Compiler

The Compiler card (runs as `writer` profile):
1. Reads ALL sections from `sections/*.md`
2. Writes `paper/final-paper.md`:
   - **Title page** with paper title
   - **Abstract** (150-250 words — written last since it summarizes the full paper)
   - **Sections** merged in order with unified voice and terminology
   - **References** — unified from `findings/references.bib`, formatted in APA 7th edition
3. Unifies terminology, removes contradictions, smooths transitions

---

## Worker Profiles

| Profile | Model | Tools | Notes |
|---------|-------|-------|-------|
| researcher | deepseek-v4-flash | terminal, file, web, browser, delegation | Phase 1 full lit review + Phase 2 section-specific extend research |
| writer | deepseek-v4-flash | terminal, file | Section writing + final compiler. No web — prevents invented sources. |
| reviewer | deepseek-v4-flash | terminal, file, web | Academic rigor check + citation verification |

**CRITICAL config per profile** — profile configs don't inherit from global:

```yaml
# profiles/researcher/config.yaml
model:
  default: deepseek-v4-flash
  provider: opencode-go
  base_url: https://opencode.ai/zen/go/v1
toolsets:
- terminal
- file
- web
- browser
- delegation
delegation:
  max_concurrent_children: 10
  max_async_children: 5
memory:
  memory_enabled: false
  user_profile_enabled: false
compression:
  threshold: 0.4
  target_ratio: 0.15
  protect_last_n: 15
  hygiene_hard_message_limit: 120
agent:
  max_turns: 120
```

```yaml
# profiles/writer/config.yaml
model:
  default: deepseek-v4-flash
  provider: opencode-go
  base_url: https://opencode.ai/zen/go/v1
toolsets:
- terminal
- file
memory:
  memory_enabled: false
  user_profile_enabled: false
compression:
  threshold: 0.4
  target_ratio: 0.15
  protect_last_n: 5
  hygiene_hard_message_limit: 50
agent:
  max_turns: 30    # higher than study — compiler reads all sections
```

```yaml
# profiles/reviewer/config.yaml
model:
  default: deepseek-v4-flash
  provider: opencode-go
  base_url: https://opencode.ai/zen/go/v1
toolsets:
- terminal
- file
- web
memory:
  memory_enabled: false
  user_profile_enabled: false
compression:
  threshold: 0.4
  target_ratio: 0.15
  protect_last_n: 5
  hygiene_hard_message_limit: 50
agent:
  max_turns: 10
```

---

## Profile Setup

If profiles don't exist:

```bash
hermes profile create researcher
hermes profile create writer
hermes profile create reviewer
```

Then copy the config YAML from the Worker Profiles section above. Each profile also needs an `.env` with the opencode-go API key:

```bash
echo 'OPENCODE_API_KEY=sk-...' > ~/.hermes/profiles/researcher/.env
echo 'OPENCODE_API_KEY=sk-...' > ~/.hermes/profiles/writer/.env
echo 'OPENCODE_API_KEY=sk-...' > ~/.hermes/profiles/reviewer/.env
```

The researcher profile additionally needs delegation config (see above). Without it, researcher defaults to 3 concurrent children.

---

## Essential Pitfalls

| Symptom | Cause | Fix |
|---------|-------|------|
| **Fake citations** | Writer invents sources it didn't find | Writer has NO web/browser tools — can only cite from findings files. |
| **Introduction written before the paper** | Cards created in wrong order | Introduction must be the LAST section (num=5). Its writer reads all previous sections. |
| **Voice drift between sections** | Each writer has no context of other sections | Compiler phase fixes this — reads all sections, unifies voice. |
| **Lit Review incomplete** | Lit Review skipped or too few sources | The Lit Review review gate enforces 20+ sources minimum. |
| **Second paper silently abandons first** | New board + board switch = old board frozen | Never start a second paper while one is running. Check board status first. |
| **Gateway blocks restart from inside** | Gateway detects child-process chain | Schedule delayed kill via background terminal: `sleep 2 && kill -9 $(pgrep -f "hermes.*gateway run")` |

---

## Directory Structure

```
/root/research-paper/{Paper-Slug}/
├── findings/
│   ├── lit-review.md          ← Phase 1: consolidated literature review
│   ├── references.bib         ← Phase 1: BibTeX citation file
│   ├── section-methodology.md ← Phase 2: section-specific research
│   ├── section-results.md
│   ├── section-discussion.md
│   ├── section-conclusion.md
│   └── section-introduction.md
├── sections/
│   ├── 00-lit-review.md        ← Phase 1: lit review section (no writer — just reference)
│   ├── 01-methodology.md       ← Phase 2: written sections
│   ├── 02-results.md
│   ├── 03-discussion.md
│   ├── 04-conclusion.md
│   └── 05-introduction.md
├── paper/
│   └── final-paper.md         ← Phase 3: compiler output
├── study-state.json
└── sections.json
```

---

## References

- `references/setup-requirements.md` — Infrastructure config (delegation, kanban, profiles)
- `references/cost-monitoring.md` — Real token/cost data from profile databases
- `templates/soul-researcher.md` — Researcher SOUL instructions
- `templates/soul-writer.md` — Writer + Compiler SOUL instructions
- `templates/soul-reviewer.md` — Reviewer SOUL instructions
- `scripts/deep-paper-runner.py` — Board creation script
- `scripts/kanban-watchdog.py` — Cron progress checker
