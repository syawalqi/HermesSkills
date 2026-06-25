# Debugging Streaming LLM Agent Pipelines

## When to Use This Reference

When a Go (or any) agent TUI that streams LLM responses **stops mid-response, hangs silently, or completes without executing tool calls** — especially when the agent uses OpenAI-compatible streaming with function/tool calling.

## The Common Bug Pattern: finish_reason Filtering

### Root Cause

Streaming API responses include a `finish_reason` field in the final chunk. Common values:

| finish_reason | Meaning | When LLM does this |
|---|---|---|
| `"stop"` | Natural completion | LLM answered without tools |
| `"tool_calls"` | LLM requested tool execution | LLM decided to call tools |
| `"length"` | Hit max_tokens | Response truncated |
| `"content_filter"` | Blocked by content filter | Rare |

**Bug pattern:** The stream parser only emits accumulated tool call deltas + `EventDone` when `finish_reason == "stop"`. When the LLM decides to call a tool, `finish_reason` is `"tool_calls"`, which is silently ignored. Result:

```
LLM says "Let me check..." → makes tool call → 
  parser reads finish_reason="tool_calls" → 
  condition check: finish_reason != "stop" → SKIP →
  no EventToolCall, no EventDone → 
  scanner EOF, goroutine exits silently →
  agent loop sees zero tool calls → sends Done →
  user sees partial response → SILENCE
```

### Fix

```go
// ❌ BUG: only handles "stop"
if choice.FinishReason != nil && *choice.FinishReason == "stop" {
    // emit tool calls + done
}

// ✅ FIX: handle ANY finish_reason
if choice.FinishReason != nil {
    // emit tool calls + done
}
```

### Why This Happens

The developer tested with simple chats (no tool calling), so `finish_reason` was always `"stop"`. Tool calls were added later but the parser's termination condition wasn't updated.

## Debugging Approach

### 1. Trace Data Flow (Systematic Debugging Phase 1)

For streaming LLM agents, trace in this order:

```
HTTP Response (SSE stream) → Parser (event/channel) → Agent Loop → TUI (channel → render)
```

At each layer, verify:
- **Parser**: Are all event types being emitted? Add debug logging or use a channel reader to verify.
- **Agent loop**: Are events being consumed and acted on? Check the for-range loop over the event channel.
- **TUI**: Are stream results being rendered? Check the Update() handler for the stream message type.

### 2. Check All Finish Conditions

Every stream parser has a termination condition. Look for:
- `finish_reason` filtering — the most common bug
- Event type filtering (only handling `EventToken`, ignoring `EventToolCall`)
- Channel close without `EventDone` — EOF should emit done, not just close

### 3. Verify with a Simple Test

Send a prompt designed to trigger a tool call:
```
"Run df -h and tell me the disk usage"
```

If the agent says "Let me check" then stops → the tool call path is broken.

### 4. Check the Accumulation Logic

Tool calls arrive as **deltas** across multiple streaming chunks:
```
Chunk 1: {tool_calls: [{index: 0, id: "call_X", function: {name: "run_command"}}]}
Chunk 2: {tool_calls: [{index: 0, function: {arguments: "{\"command\":"}}]}
Chunk 3: {tool_calls: [{index: 0, function: {arguments: "\"df -h\"}"}}]}
```

These must be **accumulated by index** and only emitted when complete (at finish_reason). Common mistakes:
- Emitting each delta immediately → causes infinite tool call displays
- Not accumulating by index → last delta overwrites previous args
- Not clearing accumulator between iterations → stale tool calls leak

### 5. Track What Gets Sent vs. What Gets Rendered

In Bubble Tea TUIs, the stream flow is:

```
Stream goroutine → chan StreamResult → tea.Msg → Update() → handleStreamResult() → updateViewport()
```

If the TUI doesn't update during streaming, check:
- Is `tea.WindowSizeMsg` being handled? Viewport must be initialized.
- Is `pollStream()` returning a `tea.Cmd` that generates the right message type?
- Is `updateViewport()` being called after each stream event?

## Bubble Tea TUI Debugging Checklist

- [ ] Viewport initialized with correct dimensions
- [ ] `tea.WindowSizeMsg` handler updates viewport dimensions
- [ ] Stream channel is polled via `tea.Cmd` (function that returns message)
- [ ] `handleStreamResult` handles ALL stream result types (Token, Reasoning, ToolCalls, ToolResult, Done, Err)
- [ ] `finalizeStream` stores all content (including reasoning) from stream state
- [ ] Loading state (spinner/indicator) shown during streaming — not just at input line, but visible in the main area
- [ ] Tool tool output truncated during streaming (3-5 lines max) to avoid flooding the viewport
- [ ] Reasoning persists after streaming ends (collapsible section)
- [ ] `ctrl+c` cancels streaming (sets loading=false, calls finalizeStream)
- [ ] Message history grows correctly — no duplicate messages from streaming

## Tool Call Display Patterns

During streaming, show tool calls as compact one-liners:
```
  ◈ run_command({"command":"df -h"})
  ◈ run_command completed
  │ exit code: 0
  │ Filesystem  Size  Used Avail ...
  │ ... (N more lines)
```

After streaming, the tool output should either:
- Be stored as a collapsible section within the assistant message
- Show truncated (first 5-8 lines) with expand option
- NOT vanish — the user needs to see what happened

## Example: Minimal Stream Test (Go)

```go
// Simulate a tool-calling stream to test the parser
func TestStreamToolCalls(t *testing.T) {
    provider := llm.NewOpenAIProvider("test", "https://api.example.com", "key")
    req := llm.ChatRequest{
        Model: "deepseek/deepseek-v4-flash",
        Messages: []llm.Message{
            {Role: llm.RoleUser, Content: "Run df -h"},
        },
        Tools: []llm.ToolDef{
            {Type: "function", Function: llm.ToolFuncDef{
                Name: "run_command",
                Parameters: map[string]interface{}{
                    "type": "object",
                    "properties": map[string]interface{}{
                        "command": map[string]interface{}{
                            "type": "string",
                        },
                    },
                    "required": []string{"command"},
                },
            }},
        },
    }
    
    events, err := provider.ChatStream(ctx, req)
    if err != nil {
        t.Fatal(err)
    }
    
    var hasToolCall, hasDone bool
    for evt := range events {
        if evt.Type == llm.EventToolCall {
            hasToolCall = true
        }
        if evt.Type == llm.EventDone {
            hasDone = true
        }
    }
    
    if !hasToolCall {
        t.Error("Expected tool call event but got none")
    }
    if !hasDone {
        t.Error("Expected Done event but got none")
    }
}
```

## Related

- `systematic-debugging` skill — full 4-phase methodology
- OpenAI streaming API docs — `finish_reason` values and SSE format
- Bubble Tea viewport documentation — handling async streams
