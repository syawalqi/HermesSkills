---
name: deep-study
title: Deep Study Pipeline
description: "Hybrid deep study pipeline — kanban for deterministic dispatch + parallel subagents for research speed. Single skill, four profiles, one workflow."
category: research
version: 4.9.0
tags: [deep-study, research, writing, kanban, subagent, parallel]
---

# Deep Study Pipeline

**Architecture:** Kanban dispatcher (deterministic code) + parallel subagents (speed).  
No LLM orchestration — the kanban dispatching is pure code that polls every 60 seconds and spawns the correct profile for each ready card.

**Single-study only:** One active board at a time. Profiles are singletons — starting a second study abandons the first.

---

## Phase 0: Scope

Decompose the topic into chapters — foundations first, then build up.  
Aim for N+ chapters for broad topics; fewer for narrow deep-dives.  
Present to user for approval. If user says "just go," proceed to Phase 1.

---

### Pre-Flight Checklist

1. **Existing boards** — `hermes kanban boards list`. If a board with the same slug exists, confirm before deleting.
2. **Leftover watchdog crons** — `hermes cron list | grep study-`. Remove if stale: `cronjob remove <id>`.
3. **Leftover workspace** — Check `/root/research-study/{Topic-Slug}/`. Confirm before wiping.
4. **Stale gateway board reference** — After deleting a board, gateway may recreate it. Runner script handles this idempotently.

---

## Phase 1: Initiate (Automated Runner)

**Your job stops after generating chapters.json and running the script.**

### Step 1: Generate chapters.json
```bash
cat > /root/research-study/{Topic-Slug}/chapters.json << 'EOF'
[{"num": 1, "topic": "...", "focus": "..."}, ...]
EOF
```

### Step 2: Run the runner script
```bash
python3 /root/.hermes/skills/research/deep-study/scripts/deep-study-runner.py \
  --topic "Full Topic Name" \
  --slug {Topic-Slug} \
  --workspace /root/research-study/{Topic-Slug}/ \
  --chapters-file /root/research-study/{Topic-Slug}/chapters.json \
  --deliver telegram:5306821896
```

The runner does everything in one shot: validates profiles, creates board, batch-creates all cards, sets up watchdog.  
**post-run fixes will probably be needed.**

### Step 3: Step back

The kanban dispatcher polls every 60s and spawns profiles as cards become `ready`.  
You do NOT get involved between now and completion.

---

## Phase 2–5: Core Workflow

See the **SOUL.md templates** at `templates/soul-researcher.md`, `soul-writer.md`, `soul-reviewer.md` for the exact instructions each profile receives.

| Phase | Profile | Toolset | Deliverable | Est. time |
|-------|---------|---------|-------------|-----------|
| **Research** | researcher (main) | terminal+file+web+browser+delegation | `research/ch{N}/` (subs) → `findings/findings_ch{N}.md` | 15-20 min |
| **Research** | researcher (sub-agents) | terminal+file+web **only** (no browser) | `research/ch{N}/sub_{M}.md` (one per sub-topic) | 15-20 min |
| **Write** | writer | terminal+file | `chapters/ch{N}-topic-slug.md` | 20-30 min |
| **Review** | reviewer | terminal+file+web | Pass/Fail with tool_trace check | 5-10 min |
| **Upload** | writer | terminal+file | rclone to GDrive + README | 5 min |

**Key RAM optimization:** Sub-agents get `terminal`+`file`+`web` only — no `browser` tool.
The main researcher keeps the browser tool for JS-heavy pages that sub-agents can't render via lynx/curl.
This saves ~200 MB per sub-agent (5 sub-agents = ~1 GB saved per research wave).

---

## Worker Profiles

| Profile | Model | Tools | Notes |
|---------|-------|-------|-------|
| runner (script) | Python — no LLM | — | Run once, exit. Creates cards, sets up cron. |
| researcher | deepseek-v4-flash | terminal, file, web, browser, delegation | Cheapest on Go ($0.14/$0.28/M). Uses `delegate_task(tasks=[])` batch mode. Sub-agents get terminal+file+web only (no browser — saves ~200 MB/subagent). Main researcher keeps browser for JS-only sites. |
| writer | deepseek-v4-flash | terminal, file | No web — prevents invented sources. |
| reviewer | deepseek-v4-flash | terminal, file, web | Checks tool_trace for real research ≥15 sources. |

**CRITICAL config per profile** — profile configs don't inherit from global:

```yaml
# profiles/researcher/config.yaml — delegation + token optimization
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
  memory_enabled: false          # ← stateless workers don't need memory
  user_profile_enabled: false
compression:
  threshold: 0.4                 # compress earlier
  target_ratio: 0.15             # compress tighter
  protect_last_n: 15             # keep fewer messages uncompressed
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
  max_turns: 10                  # writer needs ~1 turn
```

```yaml
# profiles/reviewer/config.yaml — same pattern as writer but with web tool
```

Without delegation config, researcher defaults to 3 concurrent children.
Without memory disabled, the system prompt bloats with irrelevant profile data.
Without tight compression, context balloons to 400+ messages before forced compression (wasting cached tokens).

---

### Card Lifecycle (overlapping)

```
Ch(N-1) Review ──► Ch(N) Research ──► Ch(N) Write ──► Ch(N) Review
                                          │
                                     Ch(N+1) Research
```

- Research starts when previous chapter's **Write** finishes
- Write waits for its own research AND previous chapter's Review
- Saves ~30 min per chapter vs sequential

---

## Essential Pitfalls (most impactful)

| Symptom | Cause | Fix |
|---------|-------|-----|
| **Cards stuck "ready" with 0 spawns** | Profile name mismatch (old runner used `research`/`write`/`review` instead of `researcher`/`writer`/`reviewer`) | `sqlite3 <board>/kanban.db "UPDATE tasks SET assignee='researcher' WHERE assignee='research'"` (and write→writer, review→reviewer). Runner ≥v4.1.0 handles this. |
| **Researcher limited to 3 subagents** | Profile config lacks `delegation` section → falls back to default of 3 | Add delegation config in `profiles/researcher/config.yaml` (see Worker Profiles above). |
| **Researcher writes from memory, no web search** | Model skipped tool calls | Check tool_trace in review. Fail the card → dispatcher retries. |
| **Writer invents sources** | Writer used model knowledge instead of findings | Tool-gated: writer has NO web tools, can only read findings file. |
| **Second study silently abandons the first** | New board + board switch = old board frozen mid-chapter | Never start a second study while one is running. Check board status first. |
| **Gateway blocks restart from inside** | Gateway detects child-process chain and refuses SIGTERM | Schedule delayed kill via background terminal: `sleep 2 && kill -9 $(pgrep -f "hermes.*gateway run")` |
| **Sub-agents get browser tool, RAM spikes to ~1 GB** | Researcher gives sub-agents `browser` in their toolsets — each sub-agent spawns a Playwright session (~200 MB each) | Sub-agents must get `terminal`+`file`+`web` only. `browser` is reserved for the main researcher. The SOUL template (`templates/soul-researcher.md`) sets this explicitly. |
| **Model swap suggestion without checking pricing** | User notices Go budget running low; cheaper models on Go don't exist (Flash is already cheapest) | Always check opencode-go pricing first. Flash ($0.14/$0.28/M) and MiMo-V2.5 ($0.14/$0.28/M) are cheapest. Alternatives are 2-18× more expensive. |

---

## OpenCode Go Pricing Reference

**Billing model:** Token-based pricing with dollar-value limits — NOT per-request. Each request costs based on its actual tokens at the model's per-token rate. The limits ($12/5h, $30/week, $60/month) are dollar caps. Cheaper models (Flash: $0.14 input) get vastly more requests than expensive ones (GLM-5.2: $1.40 input). This matters because switching models can reduce request count by 35× without changing behavior — but Flash is already the cheapest on Go.

| Period | Limit |
|--------|-------|
| Per 5 hours | $12 |
| Per week | $30 |
| Per month | $60 |

DeepSeek V4 Flash ($0.14 input / $0.28 output / $0.0028 cached per 1M) is the cheapest model alongside MiMo-V2.5. At 98% cache hit, each request costs ~$0.00027. The $30/week limit covers ~111K requests.

**Real-world reference:** The completed Ch01-Ch28 of the Web Development study (41 researcher sessions + subagents + 28 writer + 29 reviewer) cost **$5.53 total** — ~$0.20/chapter. The 98% cache hit rate means 336M cache reads at $0.0028/1M dominate the token volume. See `references/cost-monitoring.md` for SQL queries to verify real costs.

When the limit is hit, Go falls back to free models. If Zen credits exist, enable "Use balance" to overflow to paid credits instead.

---

## Pausing & Resuming

No single "pause board" command, but the serial dependency chain makes it easy:

**Pause:** Schedule the next `todo` task (e.g., Ch29 Research) — dispatcher skips scheduled tasks, everything downstream blocks.
```bash
hermes kanban schedule <task_id> "⏸️ Paused"
```

**Resume:** Un-schedule it back to today.
```bash
hermes kanban schedule <task_id> "Resuming"
```

Works because overlapping parent chaining cascades one blocked task to everything downstream.

---

## Token Optimization

The biggest token waste in the deep study pipeline is not the model cost — it's the **harness overhead**. Worker profiles load unnecessary data (memory, user profiles, platform configs) and keep too much uncompressed context. Instead of switching to a cheaper provider, optimize what exists.

### Profile config optimization

Worker profile configs (`profiles/researcher/config.yaml`, `writer/config.yaml`, `reviewer/config.yaml`) should be lean — ~25 lines, not 600+. Strip everything irrelevant to stateless worker sessions:

| Setting | Default | Optimized | Saving |
|---------|---------|-----------|--------|
| `memory_enabled` | `true` | **`false`** | Removes user profile + memory bloat from every session's system prompt |
| `protect_last_n` | 100 | **15** (researcher) / **5** (writer) | Keeps 85-95 fewer messages uncompressed |
| `hygiene_hard_message_limit` | 400 | **120** (researcher) / **50** (writer) | Forces compression much sooner |
| `threshold` | 0.50 | **0.40** | Starts compressing at 40% instead of 50% |
| `target_ratio` | 0.20 | **0.15** | Compresses to 15% of original instead of 20% |
| `max_turns` (writer/reviewer) | 90 | **10** | Safety net — they only need 1-2 turns anyway |

Don't bother removing config lines for TTS, STT, platform configs (Discord, Telegram, Slack, etc.) — the system prompt builder doesn't read them. Only `memory`, `compression`, `agent.max_turns`, and the toolset/ delegation sections affect token consumption. But a clean config is easier to audit.

### Cost verification (don't guess, query)

The sessions table in each profile's `state.db` stores `input_tokens`, `output_tokens`, `cache_read_tokens`. Use these instead of estimates. See `references/cost-monitoring.md` for exact SQL queries.

**Real-world reference:** The Ch01-Ch28 Web Development study cost **$5.53 total** across all profiles (336M cache reads, 23.8M fresh input, 4.5M output). Per-chapter cost: **~$0.20**. This was within the $30/week OpenCode Go limit for all 28 chapters. The user's concern about hitting weekly limits was overblown — the 98% cache rate makes everything dirt cheap.

### RAM optimization: lynx/curl instead of browser for sub-agents

The biggest RAM bottleneck in deep study is **Playwright/Chromium** — each browser session consumes ~200 MB RSS.
With 5 parallel research sub-agents, that's ~1 GB just for fetching web pages.

**Fix:** Sub-agents get `terminal`+`file`+`web` only (no `browser` tool). They use:

| Method | RAM | JS? | When |
|--------|:---:|:---:|------|
| `lynx -dump -nolist 'URL'` | ~5 MB | ❌ | Default — most HTML pages |
| `curl -sL 'URL'` | ~0 MB | ❌ | APIs, JSON, raw HTML |
| `python3 requests` | ~0 MB | ❌ | Parsing/processing |
| `browser` tool (main researcher only) | ~200 MB | ✅ | **Last resort** — JS-only sites |

**How it works:**
1. Sub-agents always try `lynx -dump` or `curl` first via terminal
2. If a page returns empty/garbled content (JS-only), they skip it and find an alternative source
3. The main researcher reviews findings; if sources are thin, it uses its own browser tool to grab 1-2 critical JS-dependent pages

**Savings:** ~200 MB/sub-agent × 5 sub-agents = **~1 GB saved per research wave**.
This is the difference between running 10 concurrent sessions vs crashing a 3.7 GB VPS.

**lynx** is pre-installed on the VPS. See `templates/soul-researcher.md` for the exact sub-agent instructions.

### When NOT to optimize

- **Don't suggest using Chinese/Asian characters in prompts to save tokens** — this is a persistent myth. Modern BPE tokenizers (GPT, DeepSeek, Llama, Claude) compress English far more efficiently: English text averages ~0.2 tokens/character while Chinese averages ~0.9 tokens/character for the same meaning. A system prompt in English uses ~40% fewer tokens than the same prompt in Chinese. When token savings are needed, focus on compression threshold, memory disable, and tool gating — never suggest language switching.
- **Don't switch to a different model on the same provider** without checking pricing first. On OpenCode Go, DeepSeek V4 Flash ($0.14/$0.28) and MiMo-V2.5 ($0.14/$0.28) are the cheapest. Other Go models are 2-18× more expensive.
- **Don't add a second provider** unless you've verified actual costs from `state.db`. The real numbers may prove the current setup is fine.
- **Don't chase $0.01/1M savings** on input tokens when the cache rate ($0.0028/1M) dominates 90%+ of token volume.

---

## References

- `references/setup-requirements.md` — Infrastructure config (delegation, kanban, profiles)
- `references/remote-browser-cdp-setup.md` — Offload Chrome to second VPS
- `references/cost-monitoring.md` — Real token/cost data from profile databases
- `references/session-cleanup.md` — DB pruning after studies
- `references/tiered-web-fetch.md` — lynx/curl vs browser tiered fetch for RAM savings
- `templates/soul-researcher.md` — Researcher SOUL.md
- `templates/soul-writer.md` — Writer SOUL.md
- `templates/soul-reviewer.md` — Reviewer SOUL.md
- `scripts/deep-study-runner.py` — Board creation script
- `scripts/kanban-watchdog.py` — Cron progress checker
