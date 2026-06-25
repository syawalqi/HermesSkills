---
name: memory-management
description: "How to handle Hermes memory operations — what to store, what not to, and how to respect user preferences about memory."
version: 2.0.0
author: Hermes Agent
license: MIT
tags: [memory, user-preferences, workflow]
---

# Memory Management

How to handle memory operations for this user.

---

## Core Rule

**Only store what the user explicitly states in conversation.** Never pull facts from external sources (vault notes, GitHub repos, config files, past sessions) and save them to memory unless the user directly said those things in the current conversation.

Memory is for capturing the user's own words and preferences — not for indexing their files or repos.

---

## What Belongs in Memory

- User's name, timezone, communication preferences
- Corrections the user makes about your behavior
- Workflow rules the user explicitly states
- Preferences about how to handle tasks

## What Does NOT Belong in Memory

- Facts inferred from reading files (vault notes, config repos, docs)
- Project details the user hasn't mentioned in this session
- Environment details (VPS specs, disk usage, etc.) — these go in session context, not persistent memory
- Anything you had to look up or discover — the user can re-tell you if needed

---

## Memory Population Pattern

When the user says "fill memory with facts" or similar:
1. Ask what they want stored, OR
2. Only store what they've explicitly said in this conversation
3. Never backfill from external sources you've read

When the user corrects memory content:
1. Remove what they didn't say
2. Keep only their explicit statements
3. Respect their preferred memory size limits

---

## Holographic Memory

Holographic is a local memory provider that stores facts with trust scores, entity resolution, and HRR (Holographic Reduced Representations) for compositional retrieval. No API key needed. Bundled with hermes-agent — not installed in `~/.hermes/plugins/`.

### Setup

1. **Set provider:**
   ```bash
   hermes config set memory.provider holographic
   ```

2. **Add plugin config section** to `~/.hermes/config.yaml` (optional but recommended — plugin works with defaults):
   ```yaml
   plugins:
     hermes-memory-store:
       db_path: $HERMES_HOME/memory_store.db
       auto_extract: true        # Auto-extract facts from conversations
       default_trust: 0.5        # Trust score for new facts (0.0-1.0)
       min_trust_threshold: 0.3  # Minimum trust for retrieval
       temporal_decay_half_life: 90  # Days until fact score decays (0 = disabled)
       hrr_dim: 1024             # HRR vector dimensions
   ```

3. **Install numpy** (REQUIRED for HRR functionality):
   ```bash
   python3 -c "import numpy; print(numpy.__version__)"  # Check first
   # If missing:
   uv pip install numpy  # or pip install numpy --break-system-packages
   ```

4. **Verify:**
   ```bash
   hermes memory status  # Should show: holographic (local) ← active
   ```

### CRITICAL: numpy dependency

Without numpy installed, holographic silently degrades to basic FTS5 keyword matching — no HRR semantic search, no probe/reason/related/compose operations. No warning is logged. This is GitHub Issue #17350.

### Rebuilding HRR Vectors

If facts exist but have no HRR vectors (e.g., added before numpy was installed):
```python
import sys
sys.path.insert(0, '/usr/local/lib/hermes-agent')
from plugins.memory.holographic.store import MemoryStore

store = MemoryStore(db_path='/root/.hermes/memory_store.db', default_trust=0.5, hrr_dim=1024)
count = store.rebuild_all_vectors(dim=1024)
print(f'Rebuilt HRR vectors for {count} facts')
store.close()
```

### Config Options Reference

| Option | Default | Description |
|--------|---------|-------------|
| `db_path` | `$HERMES_HOME/memory_store.db` | SQLite database path |
| `auto_extract` | `false` | Auto-extract facts from user messages at session end |
| `default_trust` | `0.5` | Initial trust score for new facts |
| `min_trust_threshold` | `0.3` | Facts below this are filtered from retrieval |
| `temporal_decay_half_life` | `0` | Days for fact score to halve (0 = no decay) |
| `hrr_dim` | `1024` | HRR vector dimensions (higher = more capacity, more RAM) |

### ⚠️ auto_extract: true produces noise

When `auto_extract: true`, the plugin extracts "facts" from every conversation
turn. This consistently produces **junk**: chat fragments ("the source port is
whatever i want right?"), tool notifications ("you sent a document"), context
compaction artifacts, and random questions. These get stored as
`category="user_pref"` with no tags — indistinguishable from real preferences
at a glance.

**Tradeoff:** auto_extract=true catches user statements passively (corrections,
preferences, preferences stated mid-task) without the agent manually calling
`fact_store(action='add')`. But it also grabs everything else.

**Recommendation:** Keep auto_extract=true if you do regular manual dreaming
cycles (weekly) to prune junk. Disable it if dreaming is cron-only — cron
can't clean fact_store, so noise accumulates indefinitely.

### Identifying auto-extracted junk

When reviewing fact_store, auto-extracted junk has consistent patterns:

| Signal | Example | Verdict |
|---|---|---|
| Raw chat message as content | "the source port is whatever i want right?" | Remove |
| Tool notification | "The user sent a document: capstone.docx" | Remove |
| Context compaction artifact | "CONTEXT COMPACTION — REFERENCE ONLY..." | Remove |
| Random question fragment | "so if i wanna update it i need to reinstall it?" | Remove |
| Stale setup log with wrong counts | "Holographic memory configured... 17 facts" | Remove or update |
| Proper fact with entities and tags | "User prefers autonomous execution" | Keep |

**Rule of thumb:** If the fact's content reads like something someone *said* in chat rather than something someone *is*, it's junk. Durable facts describe states, preferences, or environment — not conversation turns.

### Manual cleanup workflow

When running manual dreaming or cleaning fact_store directly:

1. **List all facts:** `fact_store(action='list', limit=100)`
2. **Categorize:** Group into keep / update / remove / merge
3. **Remove junk:** Delete auto-extracted noise (chat fragments, tool notifications, artifacts)
4. **Update stale:** Fix facts contradicted by newer info (e.g., project status changed)
5. **Merge overlaps:** When two facts cover the same topic, combine into one
6. **Verify:** Re-list to confirm clean state

**Always show the user what you plan to remove before doing it** — they said "be careful" and value verifying before irreversible changes.

### Fact Store Lifecycle

The holographic fact store has a lifecycle that differs from MEMORY.md:

```
auto_extract (passive)  →  fact_store (unlimited)  →  dreaming (consolidation)  →  MEMORY.md (bounded)
     ↑                         ↑                            ↑                          ↑
 Every turn              Stores everything            Reviews & prunes        Always visible
 Noisy                  Trust-scored                 Promotes durable facts   2,200 char limit
```

**Key differences from MEMORY.md:**
- MEMORY.md is always injected into context — agent sees it every turn
- fact_store is only visible when agent explicitly calls `fact_store` tools
- Cron jobs can't access fact_store (`skip_memory=True`) — only manual runs can clean it
- Facts with 0 retrieval count mean the compositional queries (probe, reason, related) aren't being exercised

**Keeping it clean:**
1. **Manual dreaming** (weekly): Run `hermes cron run <id>` to get full fact_store access. Prune junk, merge overlaps, decay stale facts.
2. **Cron dreaming** (daily): Analyzes fact_store via SQLite, reports health in REM. Can't modify — only recommends.
3. **Agent behavior**: When looking up entity-specific info, prefer `fact_store(probe/entity=...)` over scanning MEMORY.md. This exercises the compositional queries and trains trust scores via retrieval_count.

### MEMORY.md ↔ fact_store overlap

Both stores often hold the same facts (VPS IP, workflow, laporan style). This
is redundant — MEMORY.md is always-visible but has no search; fact_store is
searchable but never queried. Be intentional:

- **MEMORY.md**: Cross-cutting prefs, critical gotchas, things needed every turn
- **fact_store**: Entity-specific facts, project details, tool quirks — things
  useful when probed but not needed every turn

When a fact exists in both, prefer keeping it in fact_store (with entities for
compositional recall) and removing it from MEMORY.md — unless it's truly
needed every turn.

## Memory Architecture (4 Layers)

```
Layer 4: Procedural Memory    — Skills (reusable task knowledge, auto-created)
Layer 3: Semantic Memory      — Session Search (FTS5 full-text, SQLite)
Layer 2: Declarative Memory   — MEMORY.md + USER.md (bounded, always in prompt)
Layer 1: External Plugins     — Holographic, Honcho, Mem0, etc.
```

### How Promotion Works
- Raw facts auto-extracted → Holographic (Layer 1, unlimited SQLite)
- Important facts → MEMORY.md/USER.md (Layer 2, bounded, always visible)
- Repeated problems → Skills (Layer 4, reusable)
- Historical data → Session database (Layer 3, searchable on demand)

### Key Constraint
Only ONE external memory provider can be active at a time. Native MEMORY.md/USER.md always run underneath.

---

## Capacity & Condensation

MEMORY.md has a 2,200 char hard limit. Monitor usage:
- **Under 60%:** healthy, no action needed
- **60–80%:** allow replacements that reduce size, defer new additions
- **Over 80%:** critical — run condensation before any promotions

### Condensation techniques

**Merging:** When capacity is tight, group related entries by topic and merge:
- Same-domain facts (e.g. "cron delivery flag" + "VPS environment") → single entry
- Related tooling (e.g. "dashboard command" + "workflow quirks") → single entry
- Project details (e.g. "ARAHIN codebase" + "ARAHIN paper" + "ARAHIN benchmark") → single entry

The merged entry should preserve all signal while cutting redundancy. Typical savings: 20–30% per merge. Log merges to the dream diary with `MERGED:` prefix.

**Shortening:** When individual entries are verbose, trim details while keeping core signal. Target the longest entries first — they yield the most savings. Techniques:
- Remove implementation details the agent can re-derive (RAM specs, container counts, Reddit sources)
- Shorten course/project names to abbreviations (e.g. "F403 Deployment" → "F403")
- Drop business/organizational details that aren't actionable (e.g. "Bandung-based, 192 Shopee ratings, no formal business registration")
- Keep: URLs, prices, dates, commands, entity names — these are hard to re-derive

Typical savings: 15–25% per entry. Log with `CONDENSED:` prefix.

**⚠️ P8 reversion — prefer `patch` over `write_file`:** The `memory()` tool maintains
an internal cache independent of MEMORY.md on disk. When a user session calls
`memory()`, it syncs its cached state to disk — which can **silently overwrite**
any condensation you just wrote via `write_file`. This is documented as "P8 reversion"
in the `agent-dreaming-agnostic` skill and has occurred 5+ times.

**Safe approach:** Use targeted `patch` operations (one per entry) instead of
`write_file`. Each `patch` bypasses the memory tool cache. Even for 10+ entries,
sequential patches are safer than a single `write_file` rewrite.
For full condensation lifecycle management (scoring candidates, capacity thresholds,
P8 mitigation), load the `agent-dreaming-agnostic` skill — it covers the complete
dreaming pipeline.

### Backup to fact_store before deleting from MEMORY.md

When freeing space in MEMORY.md (over 80% capacity or consolidating):

1. **Before removing any entry**, save it to holographic fact_store via `fact_store(action='add', ...)` 
2. This preserves the information in durable, searchable storage that survives session resets
3. Only then remove the entry from MEMORY.md with `memory(action='remove', ...)`

This prevents important information from silently disappearing when trimming or replacing entries.

**Why not just skip the backup?** MEMORY.md has a 2,200 char limit and needs regular trimming. The fact_store is unlimited and searchable via `fact_store(action='search')` / `fact_store(action='probe')`. The two work together — MEMORY.md is what you see every turn, fact_store is what you look up on demand. Don't let the trim make information unreachable forever.

Always `read_file` MEMORY.md before any `write_file` or `patch` — entries shift between cycles and `old_string` anchors go stale.

---

## Pitfalls

- **Don't backfill from vault notes.** Reading a GitHub repo of notes does NOT mean those facts should go into memory. Only the user's direct statements belong there.
- **Don't add NIM/student ID/uni name unless user said it.** Even if you found it in their files, if they didn't state it in conversation, don't save it.
- **User said "stop" = stop immediately.** If user corrects memory behavior, fix it right away, don't ask clarifying questions.
- **Secret redaction blocks .env writes.** When setting API keys or tokens in ~/.hermes/.env, Hermes' secret redaction system intercepts and corrupts the values during file writes. The user must edit .env manually (nano/vim) for sensitive values like TELEGRAM_BOT_TOKEN. Don't attempt to write tokens via Python scripts or sed — it will fail silently.
- **Don't overcomplicate status checks.** When user asks "check if X works", run the simplest check first (e.g., `hermes gateway status`). Don't dig through logs, configs, and source code unless the simple check fails.
- **Report sizes before installing.** User is VPS resource-conscious. Always state package size and estimated resource impact before installing anything.
- **Be careful with fact_store cleanup.** User explicitly said "be careful though" when pruning facts. When removing or merging holographic facts: always list what you plan to remove first, explain why each one is junk/stale, and wait for implicit or explicit approval. Never mass-delete without showing the list. The user values their data and wants to verify before irreversible changes.
- **`fact_store(action='list')` defaults to 10 results.** This is HIGHLY misleading — if there are 42 facts, you'll see only 10 and think that's all there is. The user will be confused when you say "only 10 facts" but there are actually 4× that. **Always pass `limit=100` (or higher) when using `list`** — or better, call `list` first at the default 10 to orient, then immediately follow with `list(limit=200)` to get the full picture. This pitfall applies to both agent-to-user conversations and dreaming/consolidation sessions.
- **P8 reversion: `write_file` condensation can be silently reverted by the memory tool cache.** The `memory()` tool maintains an independent in-memory cache of MEMORY.md. When a user session calls `memory()` (add/replace/remove), it syncs its cached state to disk — overwriting any condensation written via `write_file`. Targeted `patch` operations bypass this cache entirely. Always prefer `patch` over `write_file` for MEMORY.md edits when `memory()` is unavailable (cron) or when concurrent user sessions may exist. See `agent-dreaming-agnostic` skill for full P8 lifecycle management.
- **Cron jobs cannot write to fact_store or memory().** Hermes core hardcodes `skip_memory=True` for scheduled cron jobs. Cron can analyze fact_store via SQLite (read-only) but cannot prune, add, or update facts. For fact_store maintenance, run the dreaming job manually via `hermes cron run <id>`. See `agent-dreaming-agnostic` skill for the cron workflow.

---

## Related

- hermes-agent skill: general Hermes config and setup
- agent-dreaming-agnostic skill: periodic memory consolidation — three-phase dreaming pipeline, candidate scoring, condensation, P8 reversion lifecycle, auto-extract junk analysis. Load this for full maintenance cycles.
