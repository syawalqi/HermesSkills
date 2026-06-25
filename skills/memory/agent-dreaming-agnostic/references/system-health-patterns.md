# System Health Patterns — Dreaming Cross-Cycle Tracker

Tracks recurring system health patterns identified across dreaming cycles.
Updated by each REM phase. Provides continuity so future cycles don't
re-discover the same patterns from scratch.

## How to Use

1. **Load this file** in Phase 3 REM (step: before reading dream artifacts):
   `skill_view(name='agent-dreaming-agnostic', file_path='references/system-health-patterns.md')`
2. **Check patterns** — compare the last cycle's findings against this tracker
3. **Update** — append new patterns, advance cycle counts, change status
4. **Report** — include status changes and cycle counts in REM output

## Status Legend

| Status | Meaning |
|--------|---------|
| **NEW** | First detected this cycle |
| **ACTIVE** | Still present, not resolved |
| **WORSENING** | Getting worse (more junk, higher capacity, etc.) |
| **IMPROVING** | Actively being addressed, trending down |
| **RESOLVED** | Confirmed fixed, keep in tracker for 2 cycles then archive |

---

## Active Patterns

### P1: Auto-extracted junk accumulation
- **Status:** ✅ **RESOLVED** 2026-06-24 12:08 WIB
- **First detected:** 2026-06-17 14:00
- **Last check:** 2026-06-24 23:18 UTC — **38 facts** (up from 31 — more visible at higher LIMIT). 0 low trust. 38/38 never retrieved. 4/38 auto-extract junk. 0 sensitive/credential matches. auto_extract=disabled producing no new junk.
- **Resolution:** auto_extract disabled by prior dreaming cycle (junk ratio >25%). Manual cleanup removed 41 facts including API key exposure #72. Remaining 38 facts include 4 legacy auto-extract artifacts.
- **Recommended action:** None — resolved. Keep monitoring fact store quality in occasional manual runs.

### P2: Fact store never queried
- **Status:** ACTIVE (32nd consecutive cycle)
- **First detected:** ~2026-06-14 12:10
- **Last check:** 2026-06-25 12:14 UTC — **38 facts, 38/38 (100%) never retrieved (32nd cycle)**. No change.
- **Impact:** Holographic facts exist only as MEMORY.md mirror; probe/search/reason tools never exercised
- **Recommended action:** Agent should use fact_store tools for entity lookups instead of relying solely on MEMORY.md block. Agent design choice — no dreaming cycle fix available.

### P3: MEMORY.md ↔ fact_store redundancy
- **Status:** ✅ **RESOLVED** 2026-06-24 12:08 WIB — no overlap pairs found after cleanup.
- **First detected:** 2026-06-17 14:00
- **Last check:** 2026-06-24 23:18 UTC — 0 overlap pairs confirmed. 4 auto-extract junk facts remain but are not redundant with MEMORY.md.
- **Resolution:** Fact store cleanup removed overlapping entries. Remaining facts are non-redundant with MEMORY.md.
- **Recommended action:** None — resolved.

### P4: Model.default instability
- **Status:** ✅ **ARCHIVED** 2026-06-22 23:08 — 10+ cycles stable.
- **Active period:** ~2026-06-18 to ~2026-06-22
- **Archived at:** 2026-06-22 23:08 — stable for 10+ consecutive cycles. No user toggling. No further tracking needed.

### P5: MEMORY.md capacity cycling
- **Status:** STABLE (68.5% — no P8 this cycle, 2nd consecutive clean)
- **First detected:** 2026-06-14 12:10
- **Last check:** 2026-06-25 12:14 UTC — **1,506 chars / 68.5% (26 entries)**. Condensed from 1,655/75.2% via 2 targeted patches (merged deep-study+RA, merged Expectation+Curator). No P8 reversion — capacity DECREASED from prior cycle's 76.3%.
- **Cycle pattern:** ... → 76.3% (P8 #12 partial) → **75.2% (no P8, jcode removed by user session)** → **68.5% (post-condensation)**
- **Recommended action:** Continue targeted patches exclusively. No P8 for 2nd consecutive cycle — pattern improving.

### P6: ARAHIN project completion (stale entry pending pruning)
- **Status:** RESOLVED 2026-06-19 06:20
- **Last check:** 2026-06-19 06:20 — ORYX→ARAHIN pointer (minimal, merged with ORYX entry)

### P7: opencode-go streaming instability
- **Status:** 🔴 WORSENING. **+4 net new since last check.** 81 total all-time.
- **First detected:** 2026-06-19 06:20
- **Last check:** 2026-06-25 12:14 UTC — **+4 net new** (grep delta 77→81). New stalls:
  - Jun 25 06:03 — dreaming cron (30K, v4-flash); retries at 35K, 82K, 82K (4 total)
  - Jun 25 12:03 — **THIS dreaming cycle** (30K, v4-flash, 180s)
  - Jun 25 12:08 — **THIS dreaming cycle** (68K, v4-flash, 240s)
  - Jun 25 12:13 — **THIS dreaming cycle** (123K, v4-flash, 300s)
- **Cumulative stall count:** 81 total. Rate ~1 per 3h — decelerating from peak (~1 per 1.5h) but acceleration episodes persist (this cycle: 3 consecutive).
- **Impact:** This dreaming cycle stalled 3× at escalating context (30K→68K→123K) with timeout bump 180→240→300s. Same acceleration pattern as Jun 24 06:00 (4× consecutive).
- **Candidate for MONITORED status:** Decelerating rate + 7+ cycles unchanged pattern. Recommend moving to MONITORED next cycle if trajectory continues.

### P8: MEMORY.md condensation reversion via memory tool cache conflict
- **Status:** 🔶 IMPROVING — **no P8 this cycle (2nd consecutive clean)**. Capacity DECREASED from 76.3%→75.2%→68.5%.
- **First detected:** 2026-06-20 00:04
- **Last check:** 2026-06-25 12:14 UTC — **No P8 reversion this cycle.** MEMORY.md DECREASED from 1,679→1,655→1,506 chars (76.3%→75.2%→68.5%). CLI session removed jcode entry (~58 chars) but did NOT revert prior patches. 2 new targeted patches (deep-study+RA merge, Expectation+Curator merge) applied successfully. 26 entries.
- **Root cause:** The memory() tool maintains its own internal cache independent of MEMORY.md. User session memory() calls sync cached state over condensed versions.
- **Mitigation status:** 2 more targeted patches applied. 2nd consecutive cycle with NO P8 reversion — pattern improving. User session modified MEMORY.md (removed jcode entry) but patches survived.
- **Recommended action:** (1) Continue targeted patches exclusively. (2) P8 is a permanent operating condition — never archive this pattern. (3) 2-cycle clean streak is encouraging but a single user session memory() call can still revert.

### P9: opencode-go provider-level streaming instability
- **Status:** 🔴 WORSENING. **+4 net new since last check.** 81 total.
- **First detected:** 2026-06-20 23:09
- **Last check:** 2026-06-25 12:14 UTC — **+4 net new** (81 total). THIS cycle stalled 3× at 30K→68K→123K with escalating timeout (180→240→300s). Both v4-flash and v4-pro affected at all context sizes.
- **Cumulative stall count:** 81 total. Rate ~1 per 3h — decelerating but acceleration episodes persist (this cycle: 3 consecutive).

---

## Resolved Patterns

### P7: Holographic plugin detection failure (historic — not P7 above)
- **Status:** RESOLVED 2026-06-16 12:10
- **Active period:** 2026-06-14 12:10 to 2026-06-16 07:00 (~12 cycles)
- **Root cause:** Dreaming skill checked `plugins.hermes-memory-store` section in config.yaml which didn't exist → reported as "unconfigured" for 12 consecutive cycles
- **Resolution:** Skill patched to recognize that holographic plugin is bundled with hermes-agent, not installed in `~/.hermes/plugins/`. Phase 0 now correctly detects holographic even without explicit config section.

---

## Pattern Discovery Checklist (for REM Phase)

When reviewing new dream artifacts, check each pattern below:

- [ ] **Auto-extract junk** — Any new untagged facts with no-tags or raw chat content? Compare fact count against prior cycle.
- [ ] **Fact store retrieval** — Is retrieval_count still 0 across all facts? Has probe/search/reason been called this cycle?
- [ ] **Redundancy** — Any facts promoted to MEMORY.md that duplicate holographic facts (or vice versa)?
- [ ] **Model stability** — Did user toggle model.default again? Count how many toggles.
- [ ] **MEMORY.md capacity** — What's the current char usage? Trending up or down?
- [ ] **Stale entries** — Any project completion entries (ARAHIN, etc.) that should be pruned?
- [ ] **New patterns** — Any signal that doesn't fit existing patterns? Create new entry.
- [ ] **Cron model instability (P7 → P9)** — Any new cron failures? Now provider-level (both models). Check error logs for "Stream stale" / "Broken pipe". Track stall frequency acceleration.
- [ ] **MEMORY.md condensation reversion (P8)** — Did targeted patches survive concurrent sessions? Check for capacity spikes without new entries.
- [ ] **Provider-level streaming (P9)** — Are stalls increasing in frequency? Is opencode-go degrading? Consider provider migration for cron jobs.
