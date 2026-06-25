# Aborted Dreaming Cycle Diagnostics

Known error signatures that cause dreaming cycles to abort mid-run,
bypassed with retry, or survived into REM.

## Pattern A: deepseek-v4-flash streaming stall

**Signature in errors.log:**
```
Stream stale for 180s (threshold 180s) — no chunks received.
model=deepseek-v4-flash context=~N tokens. Killing connection.
```
Followed by:
```
API call failed (attempt 3/3) error_type=ReadError
provider=opencode-go model=deepseek-v4-flash summary=[Errno 32] Broken p...
```

**Interpretation:** The underlying LLM provider (opencode-go) stopped
streaming chunks mid-response. Hermes's retry loop exhausted 3 attempts
before the session terminated. The cycle aborts because the model stopped
responding — NOT because of a workflow error.

The session did not reach Phase 2. No dream artifact was written. The
cycle's analysis is lost — next cycle must re-review the same sessions.

**Contrast with post-stall recovery:** If the retry succeeds within 3
attempts, the cycle continues and completes normally. A completed artifact
with stall errors in the log is valid — the session recovered automatically.
However, repeated stalls within the same run may degrade output quality
(shorter artifacts, skipped sections). See `references/opencode-go-stall-trajectory.md`
for the 2-stall-per-run escalation pattern.

## Pattern B: Tool errors (cron tool restrictions)

**Signature in errors.log:**
```
Tool execute_code is not whitelisted
Tool patch denied: ...
Tool read_file returned error: Background review denied non-whitelisted tool: read_file. Only memory/skill tools are allowed.
```

**Interpretation:** Cron sessions run with hardcoded `skip_memory=True` and
restricted tool whitelists. `execute_code` is often blocked in cron mode,
`patch` may be denied for files outside specific paths, and `read_file` may
be denied during certain phases (e.g. "background review" restrictions).
These are not workflow bugs — they're cron infrastructure constraints.

Unlike Pattern A (stall → abort), tool errors usually don't abort the
cycle. The cycle continues, just skips the blocked operation. The error is
logged but the dream artifact is still written (minus whatever the blocked
operation was supposed to produce).

**Cascade risk after stall:** After a Pattern A stall and recovery, the
session may be in a degraded state where tool restrictions are enforced
more strictly or the session's internal state is corrupt. This increases the
probability of Pattern B errors in the recovery phase — even for tools
(`read_file`, `patch`) that normally work in cron. If a dreaming artifact is
missing or truncated and error logs show both Pattern A and B signatures
from the same session, the cycle likely aborted due to the cascade rather
than either pattern alone. Next cycle should: (1) acknowledge the stall as
the primary cause, (2) skip re-reviewing sessions the aborted cycle was
analyzing (the tool errors didn't miss anything), and (3) re-run the
analysis fresh.

## Pattern C: Phase 2/3 write failures

**Signature:**
```
Tool memory returned error: Memory is not available.
```

**Interpretation:** Standard cron restriction (skip_memory=True). The cycle
should have fallen back to `patch` on MEMORY.md. If it didn't, the fallback
logic may be missing or the cycle aborted before Phase 2. This is a workflow
bug — fix the dreaming skill.

## Pattern D: deepseek-v4-pro streaming stall (provider-level)

**Signature in errors.log (identical to Pattern A but with pro model):**
```
Stream stale for 180s (threshold 180s) — no chunks received.
model=deepseek-v4-pro context=~N tokens. Killing connection.
```

**Interpretation:** Same as Pattern A, but the pro model also stalls.
Confirming this is provider-level degradation, not model-specific.

## Pattern F: Triple escalation — 3+ stalls with context AND timeout rising (Jun 25+)

**Signature in errors.log:**
```
.. Stall 1 .. 30K, 180s threshold ..
Stream stale for 180s ... Killing connection.
.. retry succeeds, cycle continues ..
.. Stall 2 .. 68K, 240s threshold ..
Stream stale for 240s ... Killing connection.
.. retry succeeds, cycle continues ..
.. Stall 3 .. 123K, 300s threshold ..
Stream stale for 300s ... Killing connection.
.. retry succeeds, cycle continues ..
```

**Interpretation:** Three consecutive stalls in a single dreaming run, with
BOTH context size AND stall timeout increasing with each retry. The provider
recovers eventually (all 3 retries succeed), but each stall costs more
time — 180s → 240s → 300s in the observed case. The accumulating context
(30K → 68K → 123K) means each retry processes the entire previous attempt's
output plus new prompts, creating a snowball effect.

**Distinction from Pattern E (2-stall recovery):**
- Pattern E: 2 stalls at stable context and timeout (e.g., 28K @ 180s ×2)
- Pattern F: 3+ stalls with BOTH context AND timeout escalating each time

**Impact on artifact quality:** Triple-escalation cycles still complete
(the retry mechanism works) but the 900+ seconds of stall overhead (3×
180-300s each) significantly compresses available wall time. Artifacts may
be shorter, REM analysis may be truncated, and the cycle should be
considered "degraded but successful." Next cycle should re-check for
candidates the degraded cycle may have missed.

**Differentiation from Pattern A (abort):** Pattern A = no artifact written.
Pattern F = artifact written but possibly incomplete or compressed. If an
artifact exists but is <40 lines and error logs show this pattern, consider
its session analysis unreliable and re-check candidate sessions.

## Pattern E: 2-stall-per-run escalation (emerging — Jun 21+)

**Signature in errors.log:**
```
.. Stall A at T+0 ..
Stream stale for 180s ... Killing connection.
... retries succeed, cycle continues ...
.. Stall B at T+5–10min ..
Stream stale for 240s ... Killing connection.
... retries succeed again, cycle continues ...
```

**Interpretation:** Two consecutive stalls within the same run, both
recovered by retry. The cycle completes but spends 10–15 minutes of
stall-recovery overhead. First observed Jun 21 (00:04 + 00:09 in the
same session; 06:07 in a consecutive session).

**Impact on artifact quality:** When 2 stalls occur, the cycle typically
recovers but the dream artifact may be shorter, omit Phase 2/2.5 sections,
or have truncated analysis. If an artifact is <30 lines with stall errors
nearby, consider it degraded and re-review sessions next cycle.

**Differentiation from Pattern A:** Pattern A = stall → abort (no recovery).
Pattern E = stall → recover → stall again → recover again → complete.
Both log the same `Stream stale for Ns` message. Distinguish by checking
whether a dream artifact was written at the timestamp matching the stall
time. If yes → Pattern E (recovered). If no → Pattern A (aborted).
