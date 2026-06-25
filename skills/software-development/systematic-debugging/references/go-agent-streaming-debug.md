# Case Study: Reflexion Double-Response in Streaming Go Agent

Two bugs, same symptom (response appearing twice), different root causes across two interfaces (Telegram and CLI/TUI).

## Symptom

ORYX Telegram bot responded twice to every message — original response followed by a revised version concatenated in the same message.

## Phase 1: Root Cause Investigation

**Error message:** None — behavioral bug, not a crash.

**Reproduction:** Every Telegram message triggered the double response consistently.

**Code trace (data flow):**

1. `telegrambot/handler.go` — `handleMessage()` calls `agent.RunStream()`, accumulates all `StreamResult.Token` into a `strings.Builder`, sends final string as one Telegram message.
2. `agent/loop.go` — `RunStream()` streams LLM tokens via channel. When no tool calls remain and Reflexion is enabled, it calls `RunReflexion()` which produces revised content.
3. **Bug location:** `loop.go` line ~220 — `ch <- StreamResult{Token: revisedContent}` **appends** revised content as additional tokens to the same channel.
4. `telegrambot/handler.go` — handler has no way to distinguish original vs revised tokens — concatenates everything.

**Root cause:** Reflexion was enabled (`cmd/telegram.go` line 42: `reflexCfg.Enabled = true`) but the streaming channel had no signal for "replace" vs "append."

## Phase 2: Pattern Analysis

**Working example:** The TUI (not affected — it handles streaming differently).

**Key difference:** Telegram handler treats all `Token` events as additive. No concept of "reset buffer."

## Phase 3: Hypothesis

"Adding a `Revised bool` field to `StreamResult` and resetting the handler's buffer when seen will fix the double-response."

## Phase 4: Implementation

**Changes (2 files):**

1. `agent/loop.go` — Added `Revised bool` to `StreamResult` struct. Before sending Reflexion revised content, send `StreamResult{Revised: true}` first.
2. `telegrambot/handler.go` — On `result.Revised`, call `response.Reset()` and `reasoning.Reset()` to discard original tokens.

**Verification:** `go build ./...` clean, binary rebuilt at `/usr/local/bin/oryx`.

---

## Case 2: TUI Double-Response (Stream Buffer Not Reset)

**Same symptom, different root cause.** User reported double-response in CLI (`oryx chat`), not Telegram.

**Phase 1 — Trace:** Reflexion was disabled in CLI (`cmd/chat.go` line 33: `reflexCfg.Enabled = false`), so the Reflexion path wasn't the cause. Traced the TUI rendering pipeline:
1. `tui/model.go` `handleStreamResult()` — accumulates tokens in `m.streamContent`
2. `tui/model.go` `finalizeStream()` — creates ChatMessage from `m.streamContent`, appends to `m.messages`
3. `tui/chat.go` `renderMessages()` — renders ALL `m.messages` AND `m.streamContent` at the bottom

**Root cause:** `finalizeStream()` never called `m.streamContent.Reset()`. After finalization, `m.messages` had the response AND `m.streamContent` still had the same content → rendered twice.

**Phase 4 — Fix:** Added `m.streamContent.Reset()`, `m.streamReasoning.Reset()`, `m.streamMsgs = nil` at the top of `finalizeStream()`, before reading the content into the new ChatMessage.

**Also enabled Reflexion for CLI** (`cmd/chat.go`: `reflexCfg.Enabled = true`) and added `result.Revised` handling to `handleStreamResult()` to reset stream buffers when Reflexion fires.

## Lessons

- **Streaming channels need signal types for control flow**, not just data. Adding a `Revised`/`Reset` flag is cleaner than trying to detect content boundaries.
- **Reflexion is a common source of double-response bugs** in streaming agents — the revised content must replace, not append.
- **When tracing streaming bugs**, follow the data from source (LLM stream) through channel to sink (handler). The accumulation point is where "append vs replace" decisions get made.
- **TUI rendering dual-source pattern:** If a TUI renders both a message history AND a live stream buffer, resetting the stream buffer on finalization is mandatory — otherwise content appears twice.
- **Go build PATH:** `/usr/local/go/bin/` may not be in `$PATH` — add manually with `export PATH=$PATH:/usr/local/go/bin`.
- **Always confirm which interface the user is using** before diving into code. Assuming Telegram when the user meant CLI wastes investigation time.
