# Case Study: Reflexion Causing "Stream Too Long" in Go Agent TUI

Different symptom from the double-response bug, same reflexion root cause category.

## Symptom

User reports: "the streaming response is too long in the cli." The TUI shows "streaming..." long after the LLM has finished generating tokens.

## Phase 1: Root Cause Investigation

**No error messages** — behavioral/performance bug.

**Code trace (data flow):**

1. `tui/chat.go` `handleStreamResult()` — accumulates tokens in `m.streamContent`, shows "streaming..."
2. `agent/loop.go` `RunStream()` — streams LLM tokens via channel. When no tool calls remain AND reflexion is enabled, calls `RunReflexion()` (lines 217-225).
3. `RunReflexion()` makes 1-2 additional LLM calls (critique + revision) **after** the main stream closes.
4. TUI keeps showing "streaming..." because `streamContent` is non-empty and no `Done` signal has been sent yet.
5. Only after reflexion finishes does `Done` get sent.

**Root cause:** Reflexion was enabled by default (`cmd/chat.go:33: reflexCfg.Enabled = true`). The TUI has no visual indicator for the reflexion phase — it just looks like the stream is stuck.

## Phase 2: Pattern Analysis

**Existing fix from double-response case:** Added `Revised: true` signal to reset TUI buffers. This fixed the *display* issue but not the *latency/UX* issue — the user still waits for reflexion with no feedback.

**Key insight:** The reflexion paper's intent is that the LLM reflects *within* the same response (chain-of-thought, self-correction during generation). ORYX implemented it as a separate post-stream phase with extra LLM calls — which adds latency and breaks the streaming UX.

## Phase 3: Hypothesis

"Disabling reflexion as a separate phase and adding inline reflection instructions to the system prompt will give the paper's benefit (self-correction) without the latency/UX problem."

## Phase 4: Implementation

**Changes (1 file: `cmd/chat.go`):**

1. Changed `reflexCfg.Enabled = true` → `reflexCfg.Enabled = false`
2. Added "## Thinking Style" section to system prompt instructing the LLM to reason step-by-step within the same response

**Why this works:** Modern LLMs naturally do chain-of-thought reasoning when prompted. The separate reflexion phase was solving a problem (LLM not reflecting) by adding an architectural layer (extra post-stream calls) when a prompt change suffices.

## Lessons

- **Post-stream processing with no TUI indicator looks like a bug.** If you have a phase between "LLM done" and "response finalized," the user needs to see it.
- **When a paper says "reflection," it usually means within the same forward pass,** not as a separate inference call. Prompt engineering often replaces architectural complexity.
- **"Too long" is often "too many invisible steps."** The user doesn't care about reflexion — they care about response time. If reflexion adds latency without visible benefit, disable it.
- **Always check defaults.** Reflexion was `Enabled = true` in both `chat.go` and `telegram.go`. The user didn't explicitly enable it — it was just the default.

## Reflexion Architecture Spectrum

```
[Disabled]  →  [Inline Prompt]  →  [Separate Phase]  →  [Multi-Agent Debate]
   ↑                ↑                    ↑                      ↑
 No reflection   Paper intent      What ORYX had         Overkill for most
 Fastest         Free (prompt)     3x latency            Very expensive
```

**Recommendation:** Start with inline prompt reflection. Only move to separate phase if you need structured critique with specific evaluation criteria that can't be prompted.
