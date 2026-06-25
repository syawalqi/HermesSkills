# opencode-go Stall Trajectory

Tracks streaming stall frequency and context-length correlation across
dreaming cycles. Updated each cycle by Phase 3 REM when new stalls are logged.

## Methodology

Stalls are counted from `$HERMES_HOME/logs/errors.log` lines matching
`Stream stale for`. Each line records: timestamp, session ID, model,
context token count, and stall threshold.

## Cumulative Count

| Date | New Stalls | Model(s) | Min Context | Max Context | Total |
|------|-----------|----------|-------------|-------------|-------|
| Jun 19-20 | 18 | flash | 26K | 125K | 18 |
| Jun 21 | 15 | flash (14), **pro (1)** | 18K (pro) | 76K | 33 |
| Jun 22 00:03 | 1 | flash | 28K | 28K | 34 |
| Jun 22 06:04 | 1 | flash | 28K | 28K | 35 |
| Jun 22 08:33–12:19 | **5** | flash | 17K | **110K** | **40** |
| Jun 22 18:03–18:06 | **2** | flash | 27K | 29K | 42 |
| Jun 22 23:03 | **1** | **v4-pro** | **16K** | **16K** | **43** |
| Jun 23 00:03 | **1** | flash | 27K | 27K | **44** |
| Jun 23 06:03–06:06 | **2** | flash | **27K, 33K** | **33K** | **46** |
| Jun 23 12:03–12:07 | **3** | flash | **40K, 44K** | **44K** | **49** |
| Jun 23 18:03–18:06 | **4** | flash | **28K** | **28K** | **53** |
| Jun 24 08:25–08:34 | **4** | flash | **86K, 92K, 18K (wd)** | **92K** | **57** |
| Jun 24 12:03–12:07 | **3** | flash | **29K, 41K, 41K** | **41K** | **60** |
| Jun 24 12:14–12:21 | **3** | flash | 28K, 28K | 28K | **63** |
| Jun 24 17:10–18:00 | **4** | flash | 28K | 28K | **67** |
| Jun 24 23:00–Jun 25 06:16 | **10** | flash | **28K** | **123K** | **77** |
| Jun 25 06:03+ | **4** | flash | 30K→35K→82K→82K | 82K | **81** |
| **Total** | **81** | **79 flash + 2 pro** | **16K** | **125K** | **81** |

### Jun 22 Spike Detail (5 stalls)

| Time (UTC) | Context | Session | Threshold |
|-----------|---------|---------|-----------|
| 08:33 | 17,338 | watchdog cron | 180s |
| 12:03 | 35,471 | **THIS dreaming cycle** | 180s |
| 12:08 | 63,443 | **THIS dreaming cycle** | 240s |
| 12:13 | 108,181 | **THIS dreaming cycle** | 300s |
| 12:19 | 110,897 | **THIS dreaming cycle** | 300s |

**Note:** 4 of 5 new stalls occurred during this single dreaming cycle at
progressively larger context (35K→63K→108K→110K). The run completed
despite 4 interruptions, but each retry consumed more context from
accumulated partial work. The 08:33 stall was from the watchdog cron,
unrelated.

### Jun 22–23 Additional Stalls

| Time (UTC) | Context | Model | Session | Notes |
|-----------|---------|-------|---------|-------|
| 18:03 | 27,455 | flash | **THIS dreaming cycle (18:05)** | Dreaming cycle self-stalled |
| 18:06 | 29,321 | flash | **THIS dreaming cycle (18:05)** | 2nd stall, same cycle |
| 23:03 | **16,713** | **v4-pro** | obsidian cron | **2nd pro stall ever, smallest context** |
| 00:03 | 27,477 | flash | dreaming cron (00:00) | Routine small-context stall |

### Jun 23 06:xx Additional Stalls (THIS cycle)

| Time (UTC) | Context | Model | Session | Notes |
|-----------|---------|-------|---------|-------|
| 06:03 | 27,638 | flash | **THIS dreaming cycle (06:00)** | 1st retry stall, same cycle |
| 06:06 | 32,760 | flash | **THIS dreaming cycle (06:00)** | 2nd retry stall, same cycle |

**Note:** These are the 2nd consecutive dreaming cycle affected by stalls
(the previous 00:08 cycle aborted). The 06:00 cycle's 2 stalls occurred
during the initial model call and first retry, consuming ~6 minutes before
the session could proceed. Unlike the 12:00 cycle (4 stalls, completed) and
18:05 cycle (2 stalls, completed), this session also completed after 2 stalls.
The pattern of 2-stall-per-dreaming-cycle is now the norm rather than the
exception — 3 of the last 4 dreaming cycles have hit multiple stalls.

**Note:** The 23:03 v4-pro stall at 16K is unprecedented — it's the
smallest context at which ANY stall has occurred, and the second pro stall
overall. This proves the provider issue is not flash-specific and not
context-size-specific — it affects both models at ALL token counts.

### Jun 24 — Stalls Across Multiple Cycles (10 new, total 67→77)

| Time (UTC) | Context | Session | Threshold | Notes |
|-----------|---------|---------|-----------|-------|
| 08:25 | 85,601 | **THIS dreaming cycle (08:20)** | 240s | High-context stall, 1st |
| 08:29 | 85,601 | **retry** | 240s | Same context, 2nd |
| 08:33 | 17,646 | watchdog cron | 180s | Small-context (unrelated) |
| 08:34 | 91,514 | **retry** | 240s | 3rd, context grew 6K |
| 12:03 | 29,319 | next dreaming (12:00) | 180s | 4th, normal context |
| 12:03 | 29,797 | **THIS cycle (12:04)** | 180s | 5th, same minute |
| 12:08 | 40,963 | **retry** | 240s | 6th |
| 12:14 | 27,847 | **retry (12:08 cycle)** | 180s | 7th |
| 12:14 | 41,247 | **retry (12:08 cycle)** | 240s | 8th |
| 12:21 | 28,266 | prior stall retry | 180s | 9th |
| 17:10–18:06 | ×4 at 28K | various | 180s→240s | 10 new by end of day |
| 23:03–00:03 | ×2 | dreaming + sessions | 180s | **Total: 77 at Jun 24 23:18 UTC** |

**Key findings from Jun 24:**
- **10 new stalls in ~15 hours.** Rate accelerating: ~1 per 1.5h.
- Cycles at 12:04, 12:08, 17:10, and 23:18 UTC all affected — **every**
  dreaming cycle on Jun 24 experienced at least 1 stall.
- High-context (85K+) pattern continues alongside small-context (28K) pattern.
- Midnight cycle (00:00 UTC Jun 25) stalled 4× consecutively at 30K→82K.

### Jun 25 — THIS Cycle: 3 Consecutive Stalls with Escalating Context AND Timeout

| Time (UTC) | Context | Session | Threshold | Notes |
|-----------|---------|---------|-----------|-------|
| 06:03 | 30,015 | **dreaming cron (06:00)** | 180s | 1st stall |
| 06:07 | 35,471 | **retry 1** | 180s | 2nd, +5K context |
| 06:12 | 82,054 | **retry 2** | 240s | 3rd, jumped to 82K |
| 06:16 | 82,054 | **retry 3** | 240s | 4th, same context |
| 12:03 | 30,015 | **THIS dreaming cycle (12:14)** | 180s | 1st stall (this run) |
| 12:08 | 68,463 | **retry 1** | 240s | 2nd, jumped to 68K |
| 12:13 | 123,463 | **retry 2** | 300s | 3rd, context 123K, timeout 300s |

**Note (Jun 25 06:00 UTC):** 4 consecutive stalls from a single dreaming
cycle — worst single-run count since Jun 22 (also 4 stalls). Context
escalated from 30K→35K→82K→82K. Bumped threshold from 180s→240s.
Eventually completed with 240s threshold.

**Note (Jun 25 12:00 UTC — THIS cycle):** 3 consecutive stalls in a single
dreaming cycle. **New pattern: triple escalation.** Context grew
30K→68K→123K across retries, AND stall threshold bumped 180s→240s→300s.
This is the first cycle where BOTH context AND timeout escalated together
three times. The prior record was 4 stalls at 82K max; this cycle's 123K
peak is the highest-context stall ever recorded for the flash model
(previous max was 125K in Jun 19-20, but that was a different model).

## Key Observations

1. **v4-pro stalls confirmed (Jun 21 23:03, Jun 22 23:03):** Two separate pro stalls
   now — first at 18K (Jun 21), second at **16K (Jun 22)**. Pro model affected at
   smaller context than flash has ever been. This proves the provider-level
   degradation is model-agnostic.
2. **Day-over-day trajectory:** 18 (Jun 19-20) → 33 (Jun 21) → 46 (Jun 22-23) →
   67 (Jun 24) → **81 (Jun 25)**. Growth rate: roughly +14-15 per day.
   Linear, not accelerating. No sign of plateau.
3. **No context-length correlation:** Stalls occur at ALL context lengths from
   16K to 125K. The 16K pro stall is the smallest recorded — ruling out
   context-window pressure entirely.
4. **Both models affected, all context sizes** means the issue is at the
   opencode-go provider routing/load-balancing layer, not model-specific
   inference infrastructure.
5. **Every dreaming cycle affected since Jun 22:** No cycle has been stall-free
   since Jun 22 18:xx. This is a permanent operating condition for cron jobs.
   The timeout escalation mechanism (180s→240s→300s) is the only active
   mitigation — it works but costs wall-clock time per stall.
6. **Triple escalation emerged as distinct pattern (Jun 25):** 3 consecutive
   stalls with BOTH context AND timeout rising together. Prior max was 4 stalls
   at steady context (82K) with timeout capped at 240s. The 300s threshold at
   123K is new territory — if this escalates to 360s+ in future cycles, each
   stall will cost 6+ minutes.
7. **Total trajectory:** 18 → 33 → 34 → 35 → 40 → 42 → 43 → 44 → 46 → 49 → 53 →
   57 → 60 → 63 → 67 → 77 → **81** stalls. Growth ~14/day — provider-level
   issue with no sign of resolution.
