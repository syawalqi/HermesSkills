# OpenCode-Go Provider Configuration

How to configure the opencode-go endpoint (`https://opencode.ai/zen/go/v1`) with various AI agent tools.

## Endpoint Info

| Property | Value |
|----------|-------|
| Base URL | `https://opencode.ai/zen/go/v1` |
| Auth | Bearer token via `api_key` field (standard OpenAI format) |
| Protocol | OpenAI chat-completions (NOT responses API) |
| Models | Listed at `GET /v1/models` |

## Model Naming

On opencode-go, model names do NOT use the `provider/model` convention (that's OpenRouter-style). Use bare names:

| Model ID on opencode-go | Notes |
|------------------------|-------|
| `deepseek-v4-flash` | Fast/cheap, for coding & research |
| `deepseek-v4-pro` | Slower/more capable |
| `kimi-k2.5` / `kimi-k2.6` / `kimi-k2.7-code` | Alternative models |
| `minimax-m2.5` / `minimax-m3` | Alternative models |

## Hermes Agent

In `config.yaml`, set:

```yaml
provider: opencode
base_url: https://opencode.ai/zen/go/v1
model: deepseek-v4-flash
```

No `/chat/completions` suffix needed — Hermes appends it automatically.

## ZeroClaw

ZeroClaw has a first-class `opencode` slot. The default URI points to standard Zen (`/zen/v1/`). Override to use opencode-go:

```toml
[providers.models.opencode.default]
uri      = "https://opencode.ai/zen/go/v1"
model    = "deepseek-v4-flash"
api_key  = "sk-..."   # your opencode-go key

# DO NOT set wire_api = "responses" — opencode-go only speaks
# chat-completions, not the OpenAI responses API.
```

### Troubleshooting ZeroClaw + opencode-go

| Symptom | Cause | Fix |
|---------|-------|-----|
| 404 error with HTML page returned | Wrong endpoint URI | Ensure URI ends with `/zen/go/v1` not `/zen/v1/` |
| 404 on model name | Model uses `provider/model` format | Change `deepseek/deepseek-v4-flash` → `deepseek-v4-flash` |
| 404, possibly on `/v1/responses` | `wire_api = "responses"` set | Remove `wire_api` entirely or set to `"chat_completions"` |
| "Invalid request schema" in ZeroClaw CLI | Alias/hint contains dots or slashes | Alias must be lowercase alphanumeric + underscores only |

## Other Tools (OpenAI-compatible)

Any tool that supports custom OpenAI-compatible endpoints can use opencode-go:

```bash
# For tools using OPENAI_API_KEY and OPENAI_BASE_URL
export OPENAI_BASE_URL=https://opencode.ai/zen/go/v1
export OPENAI_API_KEY=sk-...
export OPENAI_MODEL=deepseek-v4-flash
```

## Listing Available Models

```bash
curl -s https://opencode.ai/zen/go/v1/models \
  -H "Authorization: Bearer sk-..." | \
  python3 -m json.tool | grep '"id"' | head -20
```
