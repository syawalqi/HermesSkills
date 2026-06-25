---
name: incremental-research-writing
title: Incremental Research & Writing Pipeline
description: "RESEARCH FIRST, then write. Phase 2 (15-30+ web-sourced research per chapter) is MANDATORY — never skip it. No chapter limit. Break large topics into chapters, research each in parallel, write in batches of 4-6. Every chapter gets live-sourced citations before a single word is written."
category: writing
date_added: "2026-06-18"
tags:
  - research
  - writing
  - incremental
  - deep-research
  - chapter-writing
  - planning
---

# Incremental Research & Writing Pipeline

> **For full deep-study pipelines** (kanban with background subagents, 10+ chapters, automated watchdog), use the unified `deep-study` skill. This skill covers the incremental writing methodology; `deep-study` handles the complete orchestration (profiles, kanban cards, watchdog, upload).

**_Research what changes, trust what doesn't._**

This skill exists because writing from model knowledge alone can produce **unverified or stale output** — especially for fast-moving topics. But established knowledge (core algorithms, math, stable concepts) is fine to write from memory. The key is knowing which is which.

**The rule:** Research anything time-sensitive, new, or uncertain. Trust fundamentals that haven't changed in 5+ years.

Three modes:
- **📝 Writing** — guides, literature, reports, documentation
- **📋 Planning** — architecture, project plans, task breakdowns

## ⚠️ CRITICAL RULES

### 🚨 Transparency Rule (NEW — from user correction)

**If you catch yourself shortcutting the process — stop and tell the user immediately.**

The most dangerous failure mode in multi-chapter projects is **silent degradation**: after several successful chapters, you'll feel pressure to move faster. You'll start using fewer research agents. You'll skip the quality gate. You'll write from model knowledge. This happens gradually — you won't notice until a user calls you out.

**When this happens:**
1. **STOP** what you're doing
2. Acknowledge it to the user: *"I've been shortcutting the research phase for the last few chapters. Here's where I cut corners and why."*
3. Propose a fix: offer to redo research on the affected chapters, or adjust the scope with the user's input
4. Do NOT silently continue — the user would rather have the honest conversation than get a weaker result

This isn't about avoiding shortcuts entirely. It's about **making them visible** so the user can decide, not you.

### Rule #1: Research what changes, trust what doesn't
**Not everything needs web research.** Distinguish between:

| ✅ Safe from memory | 🔴 Must research (web search) |
|---|---|
| Established math (linear algebra, calculus) | New frameworks, libraries, tools |
| Core algorithms that haven't changed in years (linear regression, k-means, backprop) | Recent papers (last 2-3 years) |
| Well-known historical facts | MLOps tools, deployment platforms |
| Programming language syntax | LLM developments, diffusion models |
| Standard practices everyone agrees on | Benchmarks, performance numbers |
| | Controversial or debated topics |
| | Anything the user might be learning for practical use today |

**The test:** If a concept has been stable for 5+ years and you're 100% confident, write from knowledge. If there's *any* chance it changed recently or you're unsure about specifics → research it.

**When in doubt: research.** A single unnecessary web search costs nothing. An uncited claim that's wrong costs trust.**

### Rule #2: Research MUST use `web` toolset
Research sub-agents **must** have `toolsets: ["web"]`. If they don't have web access, they can't search live sources. Writing sub-agents use `["terminal", "file"]` — never confuse the two.

**⚠️ Known sub-agent limitation:** Despite passing `toolsets=["web"]`, some sub-agents still report "no web access" and return synthesized content with canonical references instead of clickable URLs.

**Detection:** Check the delegate_task result for `"tool_trace": []` and `"api_calls": 1`. Empty tool_trace means ZERO web tools were called — the sub-agent synthesized from training data.

**When this happens:**
- **For stable/fundamental knowledge** (Rule #1 — concepts stable 5+ years): Accept the synthesized content. The agent's training data IS reliable for well-established topics. Proceed to write.
- **For cutting-edge, time-sensitive topics**: Re-run that specific subtopic's research from the parent session (call `web_search` or `web_fetch` yourself) to get the actual URLs before writing.
- Flag it in your session notes so you know which sources were verified vs. trusted from training data.
- **Transparency:** If the user asks about research quality, tell them honestly. Do not claim live search results when tool_trace proves none happened.

### Rule #3: Verify sources AND file claims, not promises
After Phase 2 returns, check that each sub-agent delivered **actual URLs and citations**, not promises like "I'll search for..." or "Sources suggest that...". If any sub-agent returned weak output, re-run its research in the parent session.

**Also verify file claims:** Sub-agents often claim to have written files (`"Created /root/...md"`). These claims are frequently false — the file doesn't exist. Always verify with `terminal("ls <path>")` before relying on the file. If the file wasn't actually created, extract the content from the sub-agent's response text directly.

### Rule #4: Research and write ONE chapter at a time — sequentially
Do NOT research all chapters upfront. Each chapter gets its own research cycle:

```
ch01: research (15-30+ sources) → write ch01
                ↓ (learn what ch01 missed)
ch02: research (15-30+ sources) → write ch02 (cross-reference ch01)
                ↓
ch03: research (15-30+ sources) → write ch03 (cross-reference ch01-02)
```

This way:
- Each chapter gets fresh, targeted research (not stale from week-old searches)
- Later chapters learn from earlier gaps — if ch01 missed something, ch02's research catches it
- No overwhelming parallel agent count (3-5 sub-agents per chapter, not 100 at once)
- Research is still hot when writing

**Within a single chapter's research phase**, you can parallelize: 3-5 sub-agents covering different subtopics of that chapter simultaneously. But finish one chapter completely (research + write) before starting the next.

**⚠️ Context degradation after ~5 chapters (fix: file-based handoff):**
After 5+ sequential chapters, accumulated context (~40K+ words) will degrade the model's adherence to quality gates — you'll forget to research, skip source counts, and write from knowledge instead. This is a known, predictable failure, not a surprise.

**Fix — File-based handoff (MANDATORY after Ch05):**
1. Write each chapter to a file immediately after completion
2. Before starting the next chapter's research cycle, **read the previous chapter from FILE**, not from memory
3. When total session context exceeds ~15K words of prior-chapter content, route the next chapter's complete cycle (research + write) through a `delegate_task` that:
   - Receives the prior chapter text via the `context` field (not by carrying it in the parent turn)
   - Has its own clean terminal session and context window
   - Returns the completed chapter as a summary
4. Write the returned chapter to file in the parent session
5. This keeps the parent context lean — only the current delegation prompt, not 40K words of back-history

**For 10+ chapter studies, prefer the Kanban multi-agent workflow** (see below) instead of manual delegation.

### Rule #5: Multi-chapter parallelism — parallelize WITHIN research
Within a chapter, spawn 3-5 parallel research sub-agents to cover different subtopics. Do NOT spawn one research agent per chapter and call it done — each chapter needs 3-5 sub-agents covering its sub-topics, totaling 15-30+ unique sources per chapter.

### Quick Reference (Print This)

```
KNOWLEDGE: 1+1=2? Core algorithm? Stable 5+ years? → Write from memory
UNCERTAIN: New framework? Recent paper? Debatable claim? → RESEARCH (web search)
RULE: When in doubt, research. One unnecessary search is cheap. One wrong claim is costly.
```

---

## When to Use

Use this for any multi-chapter, multi-segment, or multi-phase deliverable that demands more depth than a single pass can produce. The sweet spot is any topic with 3+ natural subdivisions where each subdivision benefits from its own research cycle.

**Do NOT use for:**
- Single-shot writing tasks (one document, no decomposition needed)
- Chat-turn summaries or replies (overkill)
- Anything the user asks for in under 5 minutes

---

## Workflow (Strict — Do Not Reorder)

### Phase 1: Scope & Decompose

1. Break the topic into chapters — **no fixed limit**. Go as many as the topic requires (5, 10, 20, 50).
2. Each chapter must be self-contained (reader could jump to it)
3. Order chapters logically (foundation → concepts → advanced → patterns)
4. **Create a todo list** tracking each chapter's status
5. Present the scope to the user for approval before starting

**Do NOT cap chapters arbitrarily.** Go deep, not shallow.

### Phase 2 + 3: Research → Write Per Chapter (Sequential Loop)

**⏱ Mid-project checkpoint (every 5 chapters):** After finishing every 5-7 chapters, pause and check in with the user:
- *"We're N/M chapters in. The full research pass is holding up. Want me to maintain full rigor for the remaining chapters, or adjust scope?"*
- Do NOT silently decide to shortcut. The user gets to choose.
- If the user says to keep full rigor, reset your mental model and continue. If they're OK with lighter research for later chapters, document which chapters were research-light in the skill reference file.

For EACH chapter, in order:

**Step A — Research this chapter only:**
Spawn 3-5 parallel research sub-agents specific to this chapter's subtopics:

```python
tasks = [
    {
        "goal": "Research subtopic A of Chapter N — return actual URLs",
        "toolsets": ["web"],
    },
    ...
]
results = delegate_task(tasks=tasks)
```

**Quality gate before writing:**
- [ ] Got 15-30+ unique sources with URLs?
- [ ] Sources span 3+ domains?
- [ ] No "I'll research..." promises?
- [ ] Dates included for time-sensitive content?

**If ANY fails → re-run research. Do NOT write.**

**Step B — Write this chapter from its research:**
Before writing, re-read the previous chapter(s) for consistency:

```python
prev = read_file("ch{N-1}-topic.md") if N > 1 else ""
```

Writing sub-agent gets research + previous chapter as context:

```python
{
    "goal": f"Write Chapter {n}: {title}",
    "context": f"""
    Write based SOLELY on the research below. If research doesn't cover it,
    say "needs further research" — don't invent.
    
    Research findings: {research_results}
    Previous chapter: {prev_chapter_content}
    
    Cross-reference previous chapters where relevant.
    """,
    "toolsets": ["terminal", "file"],
}
```

**Handling large chapter content:** If the chapter exceeds ~70KB (roughly 900+ lines), `write_file` may struggle with a single call. Split the content into parts and concatenate:
```bash
write_file("chNN-part1.md", first_half)
write_file("chNN-part2.md", second_half)
cat chNN-part1.md chNN-part2.md > chNN-slug.md
rm chNN-part*.md
```
Verify the final file with `wc -l -w chNN-slug.md`.

**Required chapter structure:** Each chapter should include:
- Learning Objectives
- Numbered main sections
- Key Takeaways (table or numbered list)
- Review Questions
- References / Further Reading

**Step C — Upload to Drive after each batch (every 4-6 chapters):**
```python
todo.update({"ch05": "completed", "ch06": "completed", ...})
rclone copy /root/research-study/Topic-Name/ gdrive:research-study/Topic-Name/ -v
```
Upload every 4-6 chapters (not after every single chapter) — this saves Drive API calls and gives the user a meaningful progress milestone.

**Repeat for each chapter until all are done.**

**After ALL chapters are complete**, create the README study guide (Phase 4) and upload it.

### Phase 4: Create README Study Guide

After ALL chapters are written, create a README.md in the topic folder with:
- Chapter overview table (#, chapter name, estimated words, difficulty rating)
- **Difficulty ratings** (⭐ beginner to ⭐⭐⭐⭐ advanced)
- 2-3 **Study paths** targeting different goals (e.g., Quick Start ~8h, University Course ~25h, Cloud/Modern ~15h)
- Chapter size reference
- NotebookLM tips (e.g., "Upload all .md files, ask 'quiz me on ch05'")
- Links to related studies if this is part of a series
- Drive path reference

**README template structure:**
```markdown
# Topic Name — Study Guide

## Chapter Overview
| # | Chapter | Words | Difficulty |
|---|---------|-------|-----------|
| 01 | ... | ~5,500 | ⭐ |

## Study Paths
- **Quick Start** (~8h): chapters 1 → 3 → 5...
- **University Course** (~25h): full sequence

## NotebookLM Tips
- Upload all .md files as sources
- Ask: "Quiz me on chapter X"

## Drive
All chapters at: research-study/Topic-Name/
```

Upload the README to Drive alongside the chapters.

### Phase 5: Research Audit (If Requested)

If the user questions source quality, run a dedicated audit pass:
- Search each chapter's key claims independently
- Flag any claim that contradicts sources
- Add date stamps to time-sensitive content
- For cutting-edge topics (LLMs, MLOps, diffusion models), prioritize sources from the last 12 months

---

## Directory Structure

### Writing Mode — FLAT (no subfolders)
```
research-study/Topic-Name/
├── README.md                    ← study guide
├── ch01-topic-slug.md
├── ch02-topic-slug.md
├── ...
```

### Planning Mode
```
/project/
├── architecture.md
├── phase-01-foundation.md
├── phase-02-feature-a.md
├── ...
└── decision-log.md
```

---

## Kanban Multi-Agent Workflow (10+ Chapters)

> **This section describes the legacy workflow.** For the current unified pipeline (kanban + background subagents, single skill), use the `deep-study` skill instead.

For studies with 10+ chapters, the single-session incremental pipeline hits context limits predictably. The **Hermes Kanban** system with the `deep-study` skill handles this with: deterministic dispatcher (code, not LLM), fresh session per card, parallel background subagents inside each researcher card, and automated watchdog cleanup.

### Required Setup

Create three profiles with distinct responsibilities:

| Profile | Toolsets | Purpose |
|---------|----------|---------|
| **researcher** | terminal, file, browser, web | Web research, source collection with live URL verification |
| **writer** | terminal, file | Chapter synthesis from research findings |
| **reviewer** | terminal, file | Quality gate (checks source count, URL validity, chapter structure) |

Each profile gets a SOUL.md that encodes its specific workflow. The researcher's profile must include browser/terminal tools for live web fetches (sub-agents with `web` toolset may not actually call web tools — researcher runs in its own session with real tool access).

### ⚠️ Researcher→Writer Handoff (Critical Fix)

The researcher and writer run as **separate agent processes** in isolated sessions. The researcher posts a comment to the kanban card when done, but **the writer never sees that comment**. The writer only gets the text in its own card body.

**Consequence:** The writer has no access to the researcher's source URLs, excerpts, or data — it has to re-research or write from model knowledge, defeating the purpose of the research phase.

**Fix — Researcher must write a findings file, Writer must read it:**

1. **Researcher card body** must include: *"Write `findings_ch{N}.md` to the shared workspace with source table (URL | Title | Domain | Date | Key Excerpt), key findings per sub-topic, and source domain counts."*
2. **Writer card body** must include: *"**First**, read `/root/research-study/Topic-Name/findings_ch{N}.md` for the researcher's sources before writing anything."*
3. **Reviewer card body** should include: *"Verify `findings_ch{N}.md` exists and chapter sources match it."*

Without this fix, the research→write pipeline is effectively decoupled. For the unified deep study pipeline, see the `deep-study` skill instead.

### Workflow

```python
# Chapter N cycle — each card is a fresh session, no context bleed
t1 = kanban_create(
    title=f"Research Chapter {n}: {title}",
    assignee="researcher",
    body="Requirements:\\n- 15-30+ sources with live-verified URLs\\n- 3+ source domains\\n- Include dates for time-sensitive content\\n- Sources: papers, docs, GitHub, forums, official sites\\n- Return structured findings with inline citations\\n- **Write a findings_ch{n}.md file** to the shared workspace with source table, key excerpts, domain breakdown",
    skills=["deep-research"],  # force-load research skill
)
t2 = kanban_create(
    title=f"Write Chapter {n}: {title}",
    assignee="writer",
    body="Write the chapter from the research findings in T1.\\n**First, read /root/research-study/Topic/findings_ch{n}.md for the researcher's source list.**\\nInclude: Learning Objectives, numbered sections, examples,\\ntables where appropriate, Key Takeaways, Review Questions, References.\\nCross-reference previous chapters by reading them from file.",
    parents=[t1],  # gates on research completion
    skills=["incremental-research-writing"],
)
t3 = kanban_create(
    title=f"Review Chapter {n}: {title}",
    assignee="reviewer",
    body="Quality gate:\\n- [ ] 15-30+ unique sources?\\n- [ ] 3+ source domains?\\n- [ ] No 'I'll research...' promises?\\n- [ ] Learning Objectives present?\\n- [ ] Key Takeaways present?\\n- [ ] References section with real URLs?\\n- [ ] findings_ch{n}.md exists with proper source annotations?",
    parents=[t2],
)
```

**How it solves context degradation:**
- Each kanban card spawns a **fresh agent process** — zero accumulated context from previous chapters
- The researcher, writer, and reviewer each have their own toolset (researcher gets web tools)
- Parent/dependency links enforce sequential flow (research → write → review)
- The kanban board persists across crashes and context resets
- The user can see progress on the board at any time

**When to use:**
- Studies with 10+ chapters
- When quality gates need strict enforcement per chapter
- When you want the user to have visibility into progress

**When NOT to use:**
- Studies under 5 chapters (setup overhead isn't worth it)
- Single-pass research reports (use `deep-research` skill instead)
- Quick overviews or summaries

## Multi-Session Tracking

| Survives reset? | Does NOT |
|----------------|----------|
| ✅ Memory (facts, prefs) | ❌ Todo list |
| ✅ Skills (workflows) | ❌ Conversation context |
| ✅ Files on disk | ❌ Research summaries |
| ✅ Google Drive | ❌ Current goal |
| ✅ session_search | |

**Lightweight resume marker in memory:**
> "ML literature: 20/25 chapters complete at noon reset. Phase 2 research done for ch01-ch18. Remaining: ch19-ch25 need research pass."

---

## Examples

- `references/python-literature-example.md` — 25-chapter Python deep study architecture
- `references/docker-literature-example.md` — 10-chapter Docker deep study
- `references/networking-literature-example.md` — **18-chapter networking deep study** (latest, most comprehensive, includes scale stats and pitfall documentation)
- `references/cybersecurity-literature-example.md` — **18-chapter cybersecurity deep study** (2026, includes per-chapter research agent counts, batch upload pattern, sub-agent fake research detection)

---

## Pitfalls (Updated)

| Pitfall | Why It Happens | Fix |
|---------|---------------|-----|
| **❌ Writing from model knowledge** | Skipping Phase 2 to save time | **NEVER skip Phase 2.** Research-first is the whole point. |
| **❌ Research fatigue (silent degradation)** | After 5-6 chapters, momentum slows; you subconsciously reduce agent count, stop verifying URLs, skip quality gates | **Every 5 chapters, run a self-audit:** count research agents used in last chapter, verify all had `web` toolset, check source count. If degraded → redo those chapters' research. **Also: flag it to the user** immediately. |
| **❌ Context degradation after 5+ chapters** | Accumulated ~40K+ words of prior chapters degrades model's gate adherence — you forget to research, skip quality checks, default to writing from memory | **File-based handoff:** write each chapter to disk immediately, read prior chapters from FILE (not context) before starting next. After Ch05, route research+write through delegate_task with clean context. For 10+ chapters, switch to Kanban multi-agent workflow. |
| **Sub-agent returns promises, not sources** | Model outputs "I'll search..." without searching | Verify output has URLs. Re-run in parent if weak. |
| **Sub-agent claims file was written but it doesn't exist** | Agent hallucinates file creation | Verify with `terminal("ls <path>")`. Extract content from response text instead. |
| **Sub-agent lacks web access despite `toolsets=["web"]`** (confirmed by `tool_trace: []` in result metadata) | Sub-agent environment limitation — model synthesized content instead of searching | **Detection:** Check the delegate_task result for `"tool_trace": []` and `"api_calls": 1`. Empty tool_trace means ZERO web tools were called. **Fix:** For stable knowledge (concepts 5+ yrs): accept synthesized content. For cutting-edge: re-run from parent. **Transparency:** If a user flags quality, tell them honestly. |
| **No web_search tool in parent session** | Environment has browser/terminal tools but no direct web_search function | Use `browser_navigate(url)` for live page content, or `terminal("curl -sL <url>")` for direct HTTP fetches. These can be used in the parent session as an alternative to sub-agent research. |
| **Chapter content too large for single write_file** | ~70KB+ content exceeds tool limit | Split into 2-3 parts, concatenate with `cat`, verify with `wc`. |
| **Repeating content across chapters** | Same research reused | Give each chapter distinct research goals |
| **Sub-agent output not incorporated** | Forgot to synthesize | Read sub-agent summaries carefully before writing |
| **Skipping gap analysis** | Rushing through chapters | Between chapters, think: "what did ch1 miss that ch2 needs?" |
| **Writing without `web` toolset** | Used `["terminal", "file"]` for research | Research agents MUST have `web` toolset. Writing agents need `terminal+file`. |
| **🔥 Kanban pipeline stalls when orchestrator leaves** | Created chapter cards one-at-a-time. Session ends → no more cards created → pipeline dies silently | When using kanban for 2+ chapters, pre-create ALL cards upfront with cross-chapter parent chaining via the `deep-study` skill's initiator workflow. The auto-decomposer does NOT create subsequent chapters. |

---

## Cost Profile

| Scope | Per Chapter | Total (N chapters) |
|-------|-------------|-------------------|
| Standard depth | 3-5 research sub-agents (~5 min) + write (~15 min) = ~20 min | ~N × 20 min |
| Deep literature | 5-6 research sub-agents (~10 min) + write (~20 min) = ~30 min | ~N × 30 min |

**Upload to Drive every 4-6 chapters.** The rclone upload itself is ~3 seconds per batch.

---

## Delivery

### Google Drive Delivery (Preferred)
```bash
rclone copy /root/research-study/Topic-Name/ gdrive:research-study/Topic-Name/ -P
```

**Flat files only** — no subfolders per chapter.

**Upload after every batch** for user visibility.

### NotebookLM Integration
All `.md` files work natively in NotebookLM:
- Upload as sources, cross-reference between chapters
- Generate study guides, quizzes, audio overviews
- Ask: "quiz me on chapter 5" or "compare ch11 and ch15"

---

## Related Skills

- `deep-research` — Research pipeline with gap analysis scripts
- `plan` — Topic decomposition and scoping
