# Auto-Extract Junk Accumulation Trajectory

Tracks the rate at which `auto_extract: true` generates junk facts in the
holographic fact store. Updated by each REM phase when new cycling data
becomes available.

Provides quantitative baselines so future cycles can detect acceleration,
stabilization, or deceleration in junk production.

## Cycle History

| Date | Total Facts | Junk Facts | Junk % | New Junk This Cycle | Notes |
|------|------------|-----------|--------|---------------------|-------|
| 2026-06-16 05:00 | ~18 | - | - | - | First baseline (after initial curated batch) |
| 2026-06-17 14:00 | ~20 | ~5 | ~25% | ~5 | Manual cleanup removed #20-#26. Junk IDs: #30, #31 |
| 2026-06-18 00:03 | 24 | 4 | 17% | 4 | New junk: #32 (safe word — actually valid), #33, #34, #35 |
| 2026-06-18 06:05 | 24 | 5 | 21% | 1 | #35 (interrupt notification). Manual cleanup still pending. |
| 2026-06-18 12:07 | 37 | 11 | 30% | 6 | **Worst spike.** New junk: #43-#48 (6 in 6 hours). |
| 2026-06-19 18:04 | 44 | 13-14 | ~30% | 7 | Heavy session (288 msgs) generated 7 junk. |
| 2026-06-20 12:04 | 59 | 24 | **40.7%** | 10-11+ | **Junk ratio crossed 40%.** |
| 2026-06-20 18:04 | 59 | 24 | **40.7%** | 0 | No change (no new user sessions). |
| 2026-06-20 23:10 | 66 | 30 | **45.5%** | 6 | 2 user sessions → 6 new junk + 1 non-junk. |
| 2026-06-21 12:12 | 68 | 32 | **47.1%** | 2 | #80, #81 — token scaling fragments. All-time high. |
| 2026-06-21 18:00 | 68 | 32 | **47.1%** | 0 | No new user sessions. Stable at all-time high. |
| 2026-06-21 19:01 | 68 | 32 | **47.1%** | 0 | Routine cycle, no change. |
| 2026-06-21 23:05 | 72 | 36 | **50.0%** | 4 | 4 new junk facts (#82-#85). Junk ratio crossed 50%. API key #72 persists. |
| 2026-06-22 00:05 | 72 | 36 | **50.0%** | 0 | No change. Ongoing Telegram session exhausted. |
| 2026-06-22 06:05 | 72 | 36 | **50.0%** | 0 | No new user sessions. Stable at 50%. |
| 2026-06-22 12:00 | **72** | **36** | **50.0%** | **0** | **No new auto-extract facts. Junk ratio stabilized at 50% because no new user sessions initiated.** The ongoing Telegram session (from Jun 21) continued but did not trigger auto-extract (same session, already exhausted by prior cycles). API key #72 still present. |
| 2026-06-22 18:05 | 72 | 36 | 50.0% | 0 | No new user sessions. Only cron runs. |
| 2026-06-22 17:05 | 72 | 36 | 50.0% | 0 | Same session, already exhausted. No new junk. API key #72 persists. 24th zero-retrieval cycle. |

## Key Signals

- **CRITICAL — 50% junk ratio (all-time high, stable):** Half of stored facts are noise. Above the 25% emergency threshold for 10+ consecutive cycles. No cleanup has occurred since Jun 17 (130+ hours ago).
- **Junk production stalled only because user activity stalled:** The last new junk facts (#82-#85) arrived between Jun 21 18:00 and 23:05. Since then, zero new user sessions = zero new junk. But the ongoing Telegram session's backlog was already extracted.
- **50% threshold crossed:** Every previous dreaming cycle flagged this as critical. The ratio has climbed from 25% (Jun 17) to 50% (Jun 22) — a straight-line doubling in 5 days with zero cleanup.
- **Cron cannot clean:** Every dreaming run since Jun 17 has only been able to *flag* junk, not *remove* it. Accumulation is unbounded until a manual run executes fact_store cleanup.
- **Manual cleanup lag:** Last successful cleanup was ~130 hours ago (Jun 17 14:00). Since then, ~31+ new junk facts have accumulated without removal.
- **Auto-extract must be disabled:** At 50%, every new user session adds ~half its turn-count as junk. This ratio is structurally unsustainable — the only reason it's not climbing is that no user is active.

## Recommended Responses by Ratio

| Junk % | Response |
|--------|----------|
| <15% | Flag in REM, suggest cleanup next manual run |
| 15-25% | Urge manual cleanup via `hermes cron run <id>` |
| 25-40% | Recommend disabling `auto_extract` in REM message |
| >40% | Emergency: disable auto_extract + bulk cleanup needed |

## Extraction Patterns

Auto-extract consistently produces these categories of junk:

1. **Chat fragments** — "you went ham this time i like it", "damn i need to use that carefully"
2. **Context compaction artifacts** — "[CONTEXT COMPACTION — REFERENCE ONLY] Earlier turns were compacted..."
3. **Tool notifications** — "you sent a document", "⚡ Interrupting current task (iteration 1/60)"
4. **Random questions** — "okay that is smart but how do i know your knowledge is correct?"
5. **Raw instructions** — "i want you to update the skill", "is this the whole skill? i want the entirity"
6. **Bug reports** — "no here ill add more bugs, so if you do an inline command say /update you cannot"

All are stored as `category="user_pref"` with no tags, making them
indistinguishable from genuine user preferences without manual inspection.
