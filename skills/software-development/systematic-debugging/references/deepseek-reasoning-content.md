# DeepSeek V4 Flash `reasoning_content` Patterns

## Pattern 1: Multi-turn 400 Error

### Symptom

Multi-turn conversations with tool calling work on the first message but fail on subsequent turns with:

```
Error from provider (DeepSeek): The reasoning_content in the thinking mode
must be passed back to the API.
```

HTTP 400, `invalid_request_error`.

### Root Cause

DeepSeek V4 Flash is a reasoning model — it outputs both `content` and `reasoning_content` in its responses. When the assistant responds with tool_calls in a multi-turn conversation, the `reasoning_content` must be **captured, saved, and replayed** in the history for subsequent API requests.

The OpenAI-compatible client does NOT automatically persist `reasoning_content` — it returns it as a field on the message object, but it won't be included in history reconstruction unless you manually capture it.

### Fix

#### 1. Add column to messages table

```sql
ALTER TABLE messages ADD COLUMN reasoning_content TEXT;
```

#### 2. Capture from API response

```python
assistant_message = response.choices[0].message
reasoning_content = getattr(assistant_message, 'reasoning_content', None)
```

#### 3. Save with the message

```python
c.execute(
    "INSERT INTO messages (session_id, role, content, tool_calls, reasoning_content) VALUES (?,?,?,?,?)",
    (session_id, role, content, json.dumps(tool_calls) if tool_calls else None, reasoning_content)
)
```

#### 4. Replay when reconstructing history

```python
if tc_parsed and role == "assistant":
    msg = {"role": "assistant", "content": content or None, "tool_calls": tc_parsed}
    if rc:  # reasoning_content from DB
        msg["reasoning_content"] = rc
    messages.append(msg)
```

---

## Pattern 2: Empty Content in Non-Streaming Mode

### Symptom

Single-turn non-streaming API calls return empty `content` and `reasoning_content` filled with the model's internal thinking. The actual answer is **not in either field**.

Example response:
```json
{
  "choices": [{
    "message": {
      "content": "",
      "reasoning_content": "Thinking. 1. Analyze the Request...\n   * Goal: ...\n   ...",
      "tool_calls": null
    }
  }]
}
```

The model's thinking is in `reasoning_content` but the structured output (JSON, final answer) never appears — even as a fallback in `content`.

### Root Cause

DeepSeek V4 Flash is a **streaming-first reasoning model**. In non-streaming mode, the API returns a snapshot of the model's state at an intermediate point (after thinking but before output). The actual response generation only completes when streaming is used.

In streaming mode, the model sends:
1. **`reasoning_content` deltas** (thinking tokens) — `EventReasoning` in stream events
2. **`content` deltas** (the actual answer) — `EventToken` in stream events

BUT: for some prompts (complex classification, JSON output), DeepSeek puts the answer in `reasoning_content` deltas even during streaming, never producing `content` deltas.

### Fix: ChatCollect Wrapper

When the application expects a synchronous (non-streaming) Chat API, wrap the streaming API internally to collect content:

```go
// ChatCollect wraps ChatStream to collect content synchronously.
// Handles DeepSeek's reasoning_content placement.
func (p *Provider) ChatCollect(ctx context.Context, req ChatRequest) (*ChatResponse, error) {
    req.Stream = true
    events, err := p.ChatStream(ctx, req)
    if err != nil {
        return nil, fmt.Errorf("stream: %w", err)
    }

    var content, reasoning strings.Builder
    var toolCalls []ToolCall

    for evt := range events {
        switch evt.Type {
        case EventToken:
            content.WriteString(evt.Content)
        case EventReasoning:
            reasoning.WriteString(evt.Content)
        case EventToolCall:
            if evt.ToolCallDelta != nil {
                toolCalls = append(toolCalls, *evt.ToolCallDelta)
            }
        case EventError:
            return nil, fmt.Errorf("stream error: %w", evt.Error)
        }
    }

    // Use content if available, fall back to reasoning
    finalContent := content.String()
    if finalContent == "" {
        finalContent = reasoning.String()
    }

    return &ChatResponse{
        Content:          finalContent,
        ReasoningContent: reasoning.String(),
        ToolCalls:        toolCalls,
    }, nil
}
```

**Key design decisions:**
- **Collect both** `EventToken` and `EventReasoning` into separate buffers
- **Prefer content over reasoning** — only use reasoning as fallback if content is empty
- **Return ReasoningContent separately** — needed for Pattern 1 (history preservation in multi-turn)
- Always set `req.Stream = true` — overriding the caller if they set it false

### When to Use `ChatCollect` vs Native Streaming

| Use | When |
|-----|------|
| `ChatCollect` | You want a synchronous Chat-like API but the model requires streaming |
| Native streaming | Your application processes tokens in real-time (UI streaming, progress bars) |
| `Chat` (non-streaming) | Only for non-reasoning models (GPT-4, Claude, etc.) |

### Go Implementation Specifics

In a Go application using OpenAI-compatible API:

```go
// The raw API response fields
type message struct {
    Content          string     `json:"content"`
    ReasoningContent string     `json:"reasoning_content"`
    ToolCalls        []ToolCall `json:"tool_calls"`
}
```

When `content` is empty after non-streaming call, do NOT fall back to `reasoning_content` — it only contains thinking, not the answer. Always test with streaming first:

```python
# Quick Python test to check behavior
import openai

client = openai.OpenAI(...)

# Non-streaming — may return empty content
resp = client.chat.completions.create(
    model="deepseek-v4-flash",
    messages=[...],
    stream=False
)
print(f"content={resp.choices[0].message.content!r}")

# Streaming — should return the actual answer
full = ""
stream = client.chat.completions.create(model=..., messages=..., stream=True)
for chunk in stream:
    if chunk.choices[0].delta.content:
        full += chunk.choices[0].delta.content
print(f"stream content={full!r}")
```

---

## Pattern 3: JSON Output in Reasoning Content

### Symptom

When prompting DeepSeek V4 Flash to output JSON ("Return ONLY a JSON array"), the non-streaming response contains an analysis of the request in `reasoning_content` and empty `content`. Even with "No thinking" / "Output ONLY JSON" in the prompt, the model still thinks.

### Root Cause

DeepSeek V4 Flash is a reasoning model — it **cannot suppress its thinking**. Instructions like "No thinking" or "Output ONLY JSON" are partially followed: the model thinks in `reasoning_content` and may or may not produce the answer in `content`.

### Mitigations

1. **Use streaming (ChatCollect)** — the streaming response often contains the JSON at the end of `reasoning_content` or in `content`
2. **Extract JSON from full response text** — use a JSON array finder (`content[start:end+1]`) that searches for `[...]` in the full collected text
3. **Retry with stronger instruction** — if first call returns thinking-only, retry with: `"IMPORTANT: Respond ONLY with a JSON array. Start with [."`
4. **Use deterministic fallbacks** — for known patterns (route waypoints, place names), use Go text parsing instead of LLM JSON extraction
5. **Simple prompts work better** — shorter, more direct prompts (like `"Return a JSON array of strings"`) are more likely to produce JSON than long classification prompts

### When All Else Fails: Agent Mode

DeepSeek V4 Flash works **reliably** with tool calling (function calling) in streaming mode. If structured output via prompt fails, switch to a ReAct agent pattern where the model uses `tool_calls` to collect data, then outputs the result:

```
Non-streaming Chat with JSON prompt → ❌ unreliable
Streaming Chat with JSON prompt   → ⚠️ works for simple queries
Agent mode with tool calling      → ✅ reliable
Go-based deterministic parser     → ✅ fully reliable
```

## Applicable Models

- **DeepSeek V4 Flash** (via OpenCode Go, OpenRouter, DeepSeek direct API)
- Any reasoning model that outputs `reasoning_content` alongside the main response
- Not needed for non-reasoning models (GPT-4, Claude, etc.)

## Pattern Recognition

| Symptom | Pattern |
|---------|---------|
| 400 error mentioning `reasoning_content` | Pattern 1: missing history preservation |
| Empty `content`, thinking in `reasoning_content` | Pattern 2: non-streaming doesn't return output |
| JSON prompt produces analysis text instead of JSON | Pattern 3: reasoning model can't suppress thinking |
