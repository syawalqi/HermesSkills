---
name: deep-research
title: Deep Research Pipeline
description: "Parallel-first, multi-cycle deep research pipeline with executable scripts. Decomposes topics, spawns parallel search workers, runs gap analysis, and builds structured cited reports. Every depth claim is gate-checked."
category: research
date_added: "2026-06-04"
tags:
  - research
  - deep-research
  - web-search
  - citation
  - synthesis
  - gap-analysis
  - parallel
---

# Deep Research Pipeline

**Parallel-first, multi-cycle research.** Decompose → parallel search → extract → gap analysis → iterate → synthesize → deliver. Built so I never produce a shallow scan when the user asked for depth.

Built from scratch — not an adaptation of any existing skill. Designed to be the best research pipeline in the Hermes ecosystem.

## When to Use

Use this skill when the user asks for:
- "Do deep research on X"
- "Write a detailed report about Y"
- "Compare A and B" with depth
- "Research Z and give me a cited write-up"
- Any research request that implies more than 2-3 searches

> **For full deep-study pipelines** (kanban + background subagents, multi-chapter workflows), use the unified `deep-study` skill instead. This skill covers the research methodology; `deep-study` handles the orchestration (profiles, kanban cards, watchdog, upload).

**Do NOT use for:** quick fact-checks, simple lookups, or "what is X" questions. Those are just `web_search` calls, not research.

## Depth Commitment (Mandatory Quality Gate)

**Do not label output as "deep research" or "thorough research" unless ALL boxes are ticked:**

- [ ] **Decomposed** — topic broken into 3-5 sub-questions before first search
- [ ] **25+ searches** — minimum for academic-grade research. 15+ for quick scans.
- [ ] **2+ cycles** — initial sweep + at least one gap-analysis iteration
- [ ] **Counter-search** — for every key claim, a search for limitations/criticism/alternatives
- [ ] **3+ source domains** — mix of papers, docs, GitHub, forums, official sites
- [ ] **Every claim cited** — each factual statement has a URL or source ref
- [ ] **Uncertainty flagged** — gaps and disagreements are explicit, not papered over
- [ ] **Sources rated** — primary vs secondary vs tertiary tagged per source

**If you can't tick all boxes, call it what it is: a preliminary overview or quick scan.**

## Why This Works (The Harness Insight)

**Research depth is a harness orchestration problem, not a model capability.** The same model produces shallow output on a single-pass search and deep output when backed by parallel sub-agents plus gap analysis cycles. You don't need a better model — you need a better process.

```
Single pass:    search -> extract -> output        shallow (3-5 sources)
Multi-cycle:    decompose -> parallel search -> gap analysis ->
                counter-search -> iterate -> synthesize -> deep (15-50 sources)
```

This skill is that process. The model's reasoning is the same either way; the harness adds the depth by running more searches, finding more angles, and filling gaps through iteration.

## Requirements

- `web` toolset (for `web_search`, `web_extract` — if available)
- `browser` toolset (for `browser_navigate` — use as fallback when no `web_search` tool)
- `terminal` toolset (for `curl` — alternative for live HTTP fetches)
- `execute_code` toolset (for using pipeline scripts)
- `delegate_task` toolset (for parallel sub-agent spawning)
- No external API keys

### ⚠️ No web_search tool? Use browser + terminal instead

This skill assumes `web_search` and `web_extract` exist, but many environments only have `browser_navigate` (Playwright) and `terminal` (curl). Live research is still possible:

**Alternative 1 — browser_navigate (for interactive page content):**
```
browser_navigate("https://www.nist.gov/cyberframework") 
# Returns rendered page content with links
```

**Alternative 2 — terminal + curl (for APIs, JSON endpoints, plain content):**
```bash
# Fetch CISA KEV catalog
curl -s "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"

# Fetch EPSS score for a CVE
curl -s "https://api.first.org/data/v1/epss?cve=CVE-2024-XXXXX"

# Get arXiv paper metadata
curl -s "https://export.arxiv.org/api/query?id_list=2403.02713"

# Extract specific data with jq
curl -s "https://api.first.org/data/v1/epss" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['total'])"
```

**When to use which:**
- `browser_navigate` for documentation pages, tutorials, and interactive web apps
- `terminal + curl` for JSON APIs, structured data endpoints, and raw text
- `terminal + curl | python3` for extracting specific values from API responses
- No external API keys

## Orchestration: `delegate_task` vs `workflow`

The `workflow` tool (added by the `dynamic-workflows` plugin or built-in) is strictly more powerful than `delegate_task` for research:

| Feature | `delegate_task` | `workflow` |
|---------|:---------------:|:----------:|
| Max parallel agents | 10 | 16 (configurable up to 1000 total) |
| Pipeline (no-barrier chaining) | ❌ | ✅ |
| Progress phases | ❌ | ✅ |
| Token budget enforcement | ❌ | ✅ |
| Resume after failure | ❌ | ✅ |
| Sub-agent type selection | ❌ | ✅ (explore/plan/verification/general-purpose) |
| Structured output schema | ❌ | ✅ |

**When to use `delegate_task`:**
- Small tasks (2-5 sub-agents)
- When you need the result in the current turn, not background
- Simple parallel fan-out with no chaining

**When to use `workflow`:**
- 5+ sub-agents
- Pipeline stages (agents feed into later agents)
- Long-running research that should run in background
- Complex orchestration with branching/loops

### ⚠️ Workflow Timeout Pitfalls

When using the `workflow` tool for deep research, default timeouts are too tight:

| Timeout | Default | Recommended for deep research |
|---------|:-------:|:----------------------------:|
| `child_timeout_seconds` | 300s (5 min) | **600s (10 min)** — web research agents need time for multiple searches + extractions |
| `workflow_timeout_seconds` | 900s (15 min) | **3600s (1 hour)** — 30+ agent workflows with synthesis take time |

**Configure via:**
```
hermes config set plugins.entries.dynamic-workflows.dynamic_workflows.child_timeout_seconds 600
hermes config set plugins.entries.dynamic-workflows.dynamic_workflows.workflow_timeout_seconds 3600
```

**User-facing progress:** When a workflow is running in background, the user may ask "still running?" — check `journal.jsonl` proactively and report how many agents are active/completed so they know progress is happening.

### ⚠️ Launch Approval Blocks Gateway Sessions

By default, `require_launch_approval: true` — this blocks workflow launch on gateway (Telegram/Discord) sessions because there's no interactive approval channel. The error message says "launch approval required but no interactive channel."

**Fix for gateway use:**
```
hermes config set plugins.entries.dynamic-workflows.dynamic_workflows.require_launch_approval false
hermes gateway restart  # config change needs restart to take effect
```

### ⚠️ Config Changes Need Gateway Restart

The dynamic-workflows plugin reads config at startup. `hermes config set` changes the file immediately, but the plugin won't pick them up until `hermes gateway restart`. You cannot restart the gateway from inside a gateway session (blocked to prevent restart loops) — ask the user to run it.

### ⚠️ Backend-Dependent Limitations

`web_extract` only works if your configured extract backend supports it. When using **SearXNG** as the search backend (common on Hermes VPS setups), `web_extract` returns an error — SearXNG is search-only and cannot fetch page content.

**Workarounds for content extraction when web_extract fails:**
1. **Terminal + curl** — Use `terminal()` to fetch URLs directly (especially arXiv, GitHub READMEs, plain pages):
   ```bash
   curl -sL "https://arxiv.org/abs/XXXX.XXXXX" | grep -oP '(?<=<title>).*?(?=</title>)' | head -1
   ```
2. **Playwright browser** — Use the `mcp_playwright_browser_navigate` tool to load and snapshot pages.
3. **web_search snippets** — For papers, search result descriptions often contain enough metadata (abstract snippets, key results).
4. **arXiv export API** — Batch fetch paper metadata without HTML scraping:
   ```bash
   curl -s "https://export.arxiv.org/api/query?id_list=2304.07061,2403.02713"
   ```

When counter-search or gap analysis queries return empty results, try alternative query formulations or switch to terminal-based curl before concluding the information doesn't exist.

## Support Files

| File | Purpose |
|------|---------|
| `scripts/planner.py` | Topic decomposition → sub-questions → search query generation |
| `scripts/gatherer.py` | Parallel search + extraction via delegate_task |
| `scripts/analyzer.py` | Gap analysis on compiled findings → follow-up queries |
| `scripts/synthesizer.py` | Structured report builder with source tracking |
| `templates/report.md` | Output report format template |
| `references/community-research-tools.md` | Catalogue of community Hermes research alternatives (omh-deep-research, evey-research, kanban swarm, web-search-plus) |
| `references/benchmark-execution-pattern.md` | End-to-end pattern for running LLM benchmarks: dataset creation → runner → scorer → paper Section V |
| `references/search-engine-blocks-and-local-site-exploration.md` | Search engine CAPTCHA bypass: local site exploration technique, subagent delegation pitfalls, workarounds |
| `references/investigating-unknown-online-services.md` | Structured investigation checklist for unknown/suspicious online services: domain, company, pricing analysis, grey-market proxy red flags |
| `references/anti-bot-scraping-stack.md` | Firecrawl/Camofox/SearXNG self-hosted stack, residential proxy techniques, grey-market API proxy industry research |
| `references/specialized-research-models.md` | Catalogue of specialized deep research models (Tongyi DeepResearch, o3-deep-research, etc.) with OpenRouter availability and pricing |
| `references/live-api-verification.md` | Live public API endpoints for fact-checking research — EPSS, CISA KEV, NVD, arXiv, Semantic Scholar, crt.sh. Use terminal+curl instead of model knowledge for time-sensitive stats. |

All scripts use `hermes_tools` (available inside `execute_code`).

## Workflow

### Phase 0: Scope & Decompose

Before a single search, scope the work.

1. **Identify the real question** — What does the user actually want to know? Clarify if vague.
2. **Decompose into 3-5 sub-questions** that collectively answer the main question
3. **Identify source domains** — papers? official docs? benchmarks? GitHub? forums?
4. **Choose output format** — chat summary, markdown file, comparison table, Obsidian note
5. **Estimate depth** — quick (<10 min), standard (10-20 min), deep (20-40 min)

```python
import sys
sys.path.insert(0, '/root/.hermes/skills/research/deep-research/scripts')
from planner import ResearchPlanner

planner = ResearchPlanner()
plan = planner.decompose("Compare Python async frameworks: FastAPI vs Sanic vs Litestar")
# Returns: {topic, sub_questions, source_types, search_queries, estimated_depth}
```

### Phase 0.5: Local Site Exploration (Before External Search)

**Before running external searches, explore the target site itself.** This is especially critical when:
- The user asks about a specific website/service
- External search engines may block your VPS IP
- The site has documentation, admin panels, or API endpoints

1. **Try documentation URLs:** `/docs`, `/documentation`, `/api-docs`, `/swagger`, `/openapi.json`
2. **Check subdomains:** `api.*`, `admin.*`, `portal.*`, `docs.*`, `app.*`
3. **Extract from HTML:** Look for contact info, company details, meta tags, hidden elements
4. **Download JS files:** Look for API endpoints, config, hardcoded URLs
5. **Probe API endpoints:** `/health`, `/status`, `/v1/models`, common REST paths
6. **Check infrastructure:** SSL cert, DNS records, reverse DNS, hosting provider

This local exploration often reveals more than external search and avoids CAPTCHA issues.

### Phase 1: Parallel Sweep

Run the initial search sweep in parallel using `delegate_task`.

**Strategy:**
- Spawn 2-3 sub-agents, each owning a subset of sub-questions
- Each sub-agent runs its own searches + extractions
- Each returns a structured summary (not a dump)
- Parent context stays clean

```python
from hermes_tools import delegate_task

results = delegate_task(tasks=[
    {
        "goal": "Research sub-question 1: ...",
        "context": "Specific search instructions...",
        "toolsets": ["web"],
    },
    {
        "goal": "Research sub-question 2: ...",
        "context": "Specific search instructions...",
        "toolsets": ["web"],
    },
])
```

**When NOT to parallelize:**
- Exploratory / ill-defined topics — run single-thread Cycle 1 first to identify the angles
- Topics requiring cross-referencing — single-thread so you see all evidence together
- < 3 sub-questions — parallel overhead isn't worth it

### ⚠️ Subagent Output Verification (Critical)

**Always verify subagent summaries contain actual findings, not just promises.** Some models return thin summaries claiming "research complete" with canonical references but having executed **zero web searches**.

**🔍 Required inspection — check the delegate_task return metadata:**

Every sub-agent result includes `tool_trace` and `api_calls` fields:

```json
{
  "tool_trace": [],        // ← EMPTY = sub-agent called NO tools at all
  "api_calls": 1,          // ← "1" is just the LLM inference, NOT a web search
  "summary": "I researched..."
}
```

**Diagnostic signals of fake research:**
- `tool_trace: []` — sub-agent used **zero tools** (critical red flag)
- `api_calls: 1` + empty tool_trace — the single API call was the model's own response, not a search
- Summary contains plausible-sounding canonical URLs but no indication they were fetched
- Sub-agent claims "No live browsing was performed"
- Summary starts with "I'll research..." or "I'll search..." (promise, not result)
- No actual quotes, data, or verifiable details in the output

**What to do when you detect fake research:**

1. **DO NOT silently re-delegate** — this burns another turn and may produce the same result
2. **Tell the user** if they're paying attention or the project quality depends on it:
   > *"The sub-agents for chapters X-Y returned model-synthesized content, not live search results. I caught this because tool_trace was empty. Here's what I'm doing about it..."*
3. **For stable knowledge** (concepts stable 5+ years, core textbooks): Accept the synthesized content. Training data is reliable for well-established topics.
4. **For time-sensitive / cutting-edge topics**: Run the searches yourself in the parent session using available tools (browser_navigate, curl, or web_search if available)
5. **If your toolset lacks web search tools** (only browser/terminal available): Accept that parent-side research will be slower, and set expectations with the user

**The transparency obligation:** If you discover mid-project that earlier chapters were written from model knowledge rather than live research, flag it to the user before they discover it themselves. Propose a fix (re-run research, or keep with honest labeling). Silent shortcutting erodes trust faster than any research gap.

### Phase 2: Gap Analysis

After the initial sweep, you **must** run gap analysis before declaring "done."

**What to look for:**
- **Missing comparison** — you found A and B but not how they relate
- **Missing numbers** — claims without data, benchmarks without context
- **Missing counterpoint** — everything sounds one-sided
- **Missing context** — you know *what* but not *why*
- **Conflicting claims** — two sources disagree; which is right?
- **Missing domain** — all sources are blog posts, no papers or official docs

```python
from analyzer import GapAnalyzer

analyzer = GapAnalyzer()
gaps = analyzer.identify(findings_summary)
# Returns: [{gap_type, description, suggested_query, priority}]
```

Each gap becomes a targeted search query. Run them.

### Phase 3: Counter-Search (Required)

For every strong claim in your findings, search for the opposing view:

```
"FastAPI performance limitations site:reddit.com"
"Sanic production issues github"
"Python async framework benchmark criticism"
```

This is not optional. Skipping counter-search is the #1 reason research sounds like marketing.

```python
from hermes_tools import web_search
counter_results = web_search("FastAPI weaknesses vs competitors 2026")
```

### Phase 4: Final Synthesis

Build the structured report using the synthesizer:

```python
from synthesizer import ReportBuilder

builder = ReportBuilder()
report = builder.build(
    topic="Python Async Frameworks Comparison",
    findings=all_findings,
    sources=source_list,
    output_format="chat",  # "chat", "file", "obsidian"
)
```

**Report structure:**
```
# Research Report: [Topic]
**Date:** YYYY-MM-DD | **Depth:** Deep/Standard/Quick | **Cycles:** N

## Executive Summary
3-5 sentence synthesis of the most important findings

## Detailed Analysis
### Sub-question 1: [Title]
- Finding (Source: [URL], quality: primary)
- Finding (Source: [URL], quality: secondary)
...

## Comparison Matrix (if comparative)
| Dimension | A | B | C |
|-----------|---|---|---|

## Gaps & Uncertainties
- What wasn't found / is unclear

## Sources
1. [Title](URL) — primary — notes
2. [Title](URL) — secondary — notes
```

### Phase 5: Persist & Hand Off to Paper Writing

If the research is worth keeping:
- Save to Obsidian Research/ for future reference
- Save to `~/.hermes/documents/research/`
- Log the research via agent_logger if tracking is active

**Handoff to paper writing:** If the user's goal is an academic paper (not just a research summary), the output from Phase 4 feeds directly into the `academic-research` skill. That skill handles: SLR methodology, IEEE formatting, figure creation, reference management, and .docx generation. This skill (deep-research) produces the *research substrate* — the raw findings, gaps, and evidence — while `academic-research` handles the *paper construction* from those findings.

The bridge between the two skills happens here: structured findings with source URLs → design space dimensions → analytical patterns → paper draft. Ensure every finding in your synthesis has a verifiable source URL and is organized by analytical dimension (not by paper chronology) so the paper writer can immediately see patterns.

## Multi-Cycle Deep Research Protocol

For truly deep topics:

```
Cycle 1: Broad sweep + parallel search (15-20 searches, 5-8 extractions)
  ↓
Gap analysis: identify 3-8 gaps
  ↓
Cycle 2: Targeted gap-filling (8-12 searches, 4-6 extractions)
  ↓
Counter-search: search for limitations on every key claim
  ↓
Gap analysis 2: remaining blind spots?
  ↓
Cycle 3 (if needed): Deep dive on priority uncertainties
  ↓
Final synthesis + report build
```

**Depth is proportional to cycles, not search count.** A single cycle with 50 searches is less thorough than 3 cycles with 10 searches each, because the gap analysis between cycles is where depth comes from.

## Incremental Chapter Writing (Long-Form Research)

For multi-chapter deliverables (guides, literature reviews, comprehensive reports), use **incremental chapter writing** instead of the single-pass Phase 1→4 pipeline. This approach alternates research and writing cycles per chapter:

```text
Chapter 1:  research (15-30 sources) → extract & synthesize → write chapter 1
    ↓
Chapter 2:  research (15-30 new sources) → extract & synthesize → write chapter 2
    ↓
... (repeat for each chapter)
    ↓
Final pass: cross-reference chapters, build TOC + intro, check narrative flow
```

**Why it works:** Writing all chapters from a single research sweep produces shallow, homogeneous output. Each chapter needs its own focused research because:
- **Scope shifts** across chapters — intro, methodology, comparison, and conclusion ask different questions
- **Later chapters build on earlier ones** — writing Chapter 1 reveals gaps and angles for Chapter 2 that weren't visible at the start
- **Per-chapter gap analysis** is tighter than a single global gap analysis
- **Visible progress** — the user sees output sooner (Chapter 1 appears quickly), which builds confidence

**How to implement:**

1. **Decompose** the topic into chapters first (scope per chapter, not just sub-questions)
2. **For each chapter, cycle independently:**
   - Search 15-30 sources specific to that chapter's scope
   - Extract and synthesize findings *for this chapter only*
   - Write the full draft of the chapter with inline citations
   - **Do not merge** sources across chapters — independent research per chapter prevents contamination
3. **After all chapters written:** Cross-reference, add forward/backward pointers, build table of contents, write introduction/conclusion
4. **Final review pass:** Check narrative flow across chapters, eliminate redundancy, verify all claims cited

**When to use:**
- User explicitly asks for a "guide", "book", "literature", "comprehensive study"
- Deliverable is expected to be 5+ pages or multiple sections
- User says "chapter 1 then chapter 2", "incremental writing", or "don't write it in one go"
- Topic is broad enough that a single research sweep would produce shallow output

**When NOT to use:**
- Single report or comparison matrix (standard pipeline is faster and sufficient)
- Quick overviews or summaries
- User asks for "all at once" or doesn't specify multi-chapter structure

**Pitfalls:**
- **Context window pressure** — each new chapter must re-read prior chapters for coherence. Save partial outputs (completed chapters, source lists) to files between cycles rather than holding everything in context.
- **Research source overlap** — some sources may be relevant to multiple chapters. Re-extract per chapter rather than reusing old notes; context drift between cycles is worse than minor redundancy.
- **Don't declare done after Chapter 1** — the user expects the full document, not a teaser. Maintain a checklist of remaining chapters.
- **Model choice matters** — if the model has small context, file-based handoff between chapters is essential. Write each chapter to a file, then read it back in the next cycle.

**Todo-based progress tracking:** Use the `todo` tool to track per-chapter progress (in_progress/completed). This gives the user visible progress without asking, and prevents losing track mid-flow. See `references/chapter-progress-workflow.md` for the full pattern with implementation examples.

**Comparison: Standard pipeline vs Incremental**

| Dimension | Standard pipeline | Incremental chapter writing |
|-----------|-----------------|---------------------------|
| Research scope | Single sweep (all topics) | Per-chapter sweeps |
| Output style | Single synthesized report | Multi-chapter document |
| Best for | Comparisons, analyses, overviews | Guides, literature reviews, books |
| Context pressure | Moderate | High (must retain prior chapters) |
| User sees output | At the end | After each chapter |
| Token efficiency | Higher (one pass) | Lower (N passes) |

## Failure Modes & Recoveries

## Local Site Exploration (Critical Technique)

**When researching a specific website/service, explore the site ITSELF before relying on external search.** External search engines frequently block automated queries with CAPTCHAs (especially from VPS IPs). Local exploration often yields more detailed, accurate information.

### Exploration Checklist
1. **Documentation pages:** Try `/docs`, `/documentation`, `/api-docs`, `/swagger`, `/openapi.json`
2. **Admin panels:** Try `admin.*`, `dashboard.*`, `panel.*` subdomains
3. **Subdomain enumeration:** Check `api.*`, `app.*`, `portal.*`, `docs.*`, `dev.*`, `staging.*`, `beta.*`
4. **JavaScript extraction:** Download and analyze JS files for API endpoints, config, hardcoded URLs
5. **HTML source:** Check meta tags, hidden elements, data attributes for contact info, company details
6. **API probing:** Try common endpoints (`/health`, `/status`, `/v1/models`, `/api/v1/...`)
7. **SSL/DNS investigation:** Check certificate details, reverse DNS, hosting provider
8. **Contact discovery:** Look for WhatsApp, Telegram, email in source code

### Why This Works
- Sites often have more detail than their marketing pages show
- Admin panels reveal tech stack, features, API structure
- JavaScript files contain hardcoded URLs, configs, and API patterns
- DNS/hosting info reveals infrastructure and sometimes company identity

### See Also
`references/search-engine-blocks-and-local-site-exploration.md` for full details and examples.
`references/investigating-unknown-online-services.md` for structured investigation checklist (domain, company, pricing, grey-market red flags).

## Failure Modes & Recoveries

| Symptom | Root cause | Fix |
|---------|-----------|-----|
| All sources from one domain | No `site:` targeting | Re-search with `site:arxiv.org`, `site:github.com` |
| **All search engines blocked (CAPTCHA)** | VPS IP flagged by Google/Bing/Brave | **Switch to local site exploration** — examine the target site directly via curl/browser. Check /docs, admin panels, subdomains, JS files. See "Local Site Exploration" section above. |
| Sub-agent returns vague summary | Goal too broad OR model thin-output issue | Narrow each delegate_task to a specific sub-question. If model returns "I'll search..." without results, run searches directly in parent session. |
| **Subagent returns "I'll search..." with no actual results, or `tool_trace: []` with only 1 `api_calls`** | Model delegation failure — sub-agent never called any web tools | **Do NOT re-delegate** — same model will fail again. Run searches directly in parent session (use browser_navigate or terminal+curl). Verify tool_trace field in the result object. If the user is tracking quality, tell them. |
| **No web_search tool available in environment** | Toolset has browser/terminal but not web_search | Use `browser_navigate(url)` to load pages and extract content, or `terminal("curl -sL <url>")` for APIs and raw data. Both provide live, verifiable results. |
| **Sub-agent context degradation in long studies** | After 5+ research delegation rounds, parent context holds 40K+ words of prior findings — model starts ignoring quality gates, skipping searches, accepting thin output | **File-based handoff:** save sub-agent findings to `findings_chN.json` files between rounds, read them back from file instead of holding everything in context. For 10+ round studies, use the unified `deep-study` skill — kanban dispatcher + background subagents for parallel research (v0.17.0+). |
| web_extract fails with SearXNG | Backend is search-only | Fall back to terminal + curl, Playwright browser, or search-snippet extraction (see Requirements section) |
| No counter-search done | Skipped Phase 3 | Go back and search for "X problems / vs Y" |
| Claims without citations | Skipped source capture | Re-extract and capture URLs before writing findings |
| **Iteration budget exhausted (45/45) 🔄** | Researcher burns through 45 tool-call iterations doing curl searches + delegate_task. Each curl call and delegate spawn counts as 1 iteration. Session is forced to summarize mid-research, card gets blocked. | **Detect:** Block reason contains "iteration budget" or "maximum iterations". **Prevent:** Reduce sequential curl calls — batch API endpoints, use `execute_code` for scraping loops. **Recover:** `hermes kanban reassign --reclaim` spawns a fresh worker with a new iteration budget. Set up kanban watchdog to auto-heal this pattern (see deep-study skill). |
| **Fabricated comparison numbers** | Agent invents F1/accuracy scores for other papers to sound more convincing | **NEVER cite specific numbers from other papers unless you verified them from the actual source.** Use qualitative comparisons ("comparable to" / "better than") when exact numbers aren't verified. This is a research integrity violation, not a minor formatting issue. |
| Report too long for chat | Output format mismatch | Use `output_format="file"` and send as document |
| Gap analysis finds nothing | Not looking hard enough | Re-read findings as a skeptic. Everything has gaps. |
| Context limit hit | Too sequential | Save partial findings to file, continue in fresh context |

## Cost Profile

| Scope | Time | Tool calls | Tokens (estimate) |
|-------|------|-----------|-------------------|
| Quick scan | 1-3 min | 3-5 search, 1-3 extract | 5-15K |
| Standard report | 5-15 min | 10-20 search, 5-10 extract | 20-50K |
| Deep research | 20-40 min | 25-50 search, 10-20 extract | 50-150K |
| Literature review | 40-90 min | 40-80 search, 20-40 extract | 100-300K |

## Best Practices

1. **Prefer primary sources** — official docs, papers, GitHub repos over blog interpretations
2. **Cross-reference every claim** — two sources per fact minimum
3. **Flag uncertainty explicitly** — "⚠️ Source X claims Y, but no corroboration found"
4. **Save progress on interruption** — write mid-research state to a temp file
5. **Check dates** — if newest source is 2 years old on a fast-moving topic, flag it
6. **Rate sources during extraction** — not after. Tag `[primary/secondary/tertiary]` immediately
7. **Batch verify citations** before final delivery — every URL should resolve
8. **Log the research** — track via agent_logger for visibility
9. **arXiv rate limiting** — HTML scraping (`arxiv.org/abs/ID`) allows ~1 req/sec. For batch verification of 5+ IDs, use the arXiv export API instead (`export.arxiv.org/api/query?id_list=...`) which returns all metadata in one XML response. When iterating with curl, `sleep 1` between requests is sufficient (not the 2s commonly recommended).

## Related Skills

- `academic-research` — Formal academic literature reviews with citation management
- `arxiv` — Search arXiv papers by keyword, author, category
- `llm-wiki` — Build a structured knowledge base from research
