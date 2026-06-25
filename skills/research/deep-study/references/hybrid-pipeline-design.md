# Hybrid Pipeline: Kanban + Background Subagents

## The Problem

The old v0.16 deep study pipeline used kanban with profile-level workers:
- Each worker was **one LLM doing everything sequentially** (20 searches one-by-one)
- 3 profiles per chapter × 25 chapters = 75 cards, each booting a cold session
- ~60 min research + ~30 min write + ~15 min review per chapter = ~90 min wall-clock
- +20 min cron latency between each step
- Total: **~3-4 days for 25 chapters**

## Why Not Pure Subagents?

v0.17.0 introduced `delegate_task(background=True)` — subagents that run asynchronously. Pure subagent mode would be:

```
Main agent → spawns 25 research subagents in parallel
           → spawns writers as results arrive
           → chapters stream back as conversation turns
```

**Faster, but two problems:**

1. **Trust gap** — The main agent is an LLM. After 6+ chapters, it might get lazy and just tell subagents "write from training data" instead of doing real research. This happened in the old pre-kanban pipeline (the exact bug the user recalls).

2. **No visibility** — Results arrive as conversation turns. No board to inspect, no DB to query, no cron pings to Telegram.

## The Hybrid Solution

**Keep kanban for orchestration (trust layer), use subagents inside researcher cards (speed layer).**

```
Kanban dispatcher (CODE) → reads SQLite → spawns researcher profile
  → Researcher decomposes into 3-5 sub-topics
  → Spawns background subagents for EACH sub-topic (parallel!)
  → Collects results → compiles findings_ch{N}.md → marks card done
```

**Why this works:**

| Layer | Component | Why it's trustworthy |
|-------|-----------|---------------------|
| Orchestration | Kanban dispatcher | **Code, not LLM** — reads cards from DB, assigns workers, moves state. Can't get lazy, can't decide to skip a card. |
| Isolation | Profile per card | Each card boots a **fresh Hermes session** with zero context from prior chapters. No "I've done 6 of these already" fatigue. |
| Tool gates | Worker tool config | Researcher has web+browser. Writer has ONLY file tools. **Physically can't** research even if it wanted to. Reviewer has web for URL spot-checks. |
| Speed | Background subagents | Inside the researcher card, 3-5 sub-agents search sub-topics **in parallel**. Instead of 1 LLM doing 20 searches sequentially (~60 min), 3-5 subagents each search 5-10 sources (~15-20 min). |
| Quality | Tool_trace verification | Reviewer checks the subagent result metadata. `tool_trace: []` = no tools called = FAIL. Catches the "wrote from memory" problem programmatically. |

## Performance Comparison

| Metric | v0.16 Kanban (old) | v0.17 Hybrid (new) |
|--------|-------------------|-------------------|
| Research per chapter | ~60 min (sequential) | ~15-20 min (3-5 parallel subagents) |
| Write per chapter | ~30 min | ~20-30 min (similar) |
| Review per chapter | ~15 min | ~5-10 min (similar) |
| Cron latency between steps | ~20 min | ~20 min (same) |
| **Total per chapter** | **~90-120 min** | **~45-60 min** |
| **25 chapters total** | **~3-4 days** | **~1-2 days** (overlapping) |
| Pipeline oversight | Cron watchdog pings Telegram | Same (kanban unchanged) |
| Quality guarantee | Reviewer checks counts | Reviewer checks tool_trace + counts |

## Key Design Decisions

1. **Overlapping chaining** — Ch(N+1) Research starts when Ch(N) Write finishes (not Review). Saves ~30 min per chapter. Write still gates on its own research + previous review for cross-referencing.

2. **Subagent decomposition** — Researcher must decompose into 3-5 sub-topics *before* spawning subagents. Not 1 subagent for the whole chapter (too broad) and not 10+ subagents (too granular, overhead dominates).

3. **Tool gating** — Writer has NO web/browser tools. This is enforced at the profile config level, not by instruction. The writer literally cannot open a web page or run a web search even if the model decides to.

4. **Sequential fallback** — If `delegate_task` is not available (pre-v0.17 or restricted), the researcher falls back to sequential search. Slower but still produces findings.

5. **Initiation** — The initiator profile (deepseek-v4-pro) still creates cards and sets up the watchdog. This is unchanged from v0.16. The pro model handles the complex cardinality of 75+ cards with correct chaining.
