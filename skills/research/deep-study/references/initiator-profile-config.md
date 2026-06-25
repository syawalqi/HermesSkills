# ⚠️ DEPRECATED — Initiator Profile Configuration

**The deep-study skill v4.0.0+ no longer uses the initiator profile.** The Python runner script (`scripts/deep-study-runner.py`) handles board + card creation directly.

This reference is kept for:
- Manual profile configuration troubleshooting
- Users who still use the initiator profile for non-deep-study tasks
- Historical reference

---

# Initiator Profile Configuration

The initiator profile requires explicit provider configuration. Unlike the default profile (which inherits from the global config), the initiator has its own `config.yaml` that completely overrides its model section. Without the right fields, it falls back to `api_key=EMPTY` and the profile silently fails.

## Working Config

**`~/.hermes/profiles/initiator/config.yaml`:**
```yaml
model:
  default: deepseek-v4-pro
  provider: opencode-go
  base_url: https://opencode.ai/zen/go/v1
toolsets:
  - terminal
  - file
  - cronjob
agent:
  environment_probe: false
```

**`~/.hermes/profiles/initiator/.env`:**
```
OPENCODE_GO_API_KEY=sk-your-key-here
```

## Critical Rules

1. **Profile `.env` is REQUIRED.** The initiator does NOT inherit `OPENCODE_GO_API_KEY` from the global `.env` when it has its own config.yaml. The key must be in the profile's `.env`.

2. **`model.provider` must match the provider name** (e.g. `opencode-go`). Without it, credential resolution falls back to `api_key=EMPTY`.

3. **`model.base_url` must be set** — the provider needs the endpoint to make API calls. Without it, the request goes to the wrong URL or fails silently.

4. **`toolsets` must be a proper YAML list** (`- terminal`), not a Python-style string (`'[''terminal'']'`). The single-quoted string format silently breaks tool availability. Include `cronjob` in toolsets so the cleanup card can pause the watchdog.

5. **Do NOT put `# comments` as the only content** in the profile `.env`. Even empty/comment-only `.env` files block global `.env` inheritance while providing no actual credentials.

6. **Check for DUPLICATE `OPENCODE_GO_API_KEY` lines in the GLOBAL `.env`.** This session had TWO lines — one commented out at line 98 and one active at line 478. The `#`-commented line appears first and can fool `grep` into showing the wrong one. Use `grep -v '^#' .env | grep OPENCODE_GO` to find only active keys.

## Symptoms of Misconfiguration

| DEBUG log line | Meaning | Fix |
|---|---|---|
| `resolve_runtime_provider returned api_key=EMPTY` | Key not found in profile `.env` or config | Add `OPENCODE_GO_API_KEY` to profile `.env` |
| `self.api_key=no-key-r...ired` | Hardcoded fallback when no key resolves | Ensure provider name matches exactly (opencode-go, not opencode_go or OpenCode-Go) |
| `HTTP 401: Invalid API key` | Key exists but is wrong or expired | Verify key via curl: `curl -s https://opencode.ai/zen/go/v1/chat/completions -H \"Authorization: Bearer $KEY\" -H \"Content-Type: application/json\" -d '{\"model\":\"deepseek-v4-pro\",\"messages\":[{\"role\":\"user\",\"content\":\"hi\"}],\"max_tokens\":10}'` |
| `toolsets: '[''terminal'',''file'',''cronjob'']'` | Misformatted YAML — toolsets is a string, not a list | Rewrite as proper YAML list with `- ` prefix per item |

## Test After Config

```bash
hermes -p initiator chat -q "Say hello briefly."
# Should respond without 401 error
# DEBUG line should show: api_key=sk-xxx...xxx (not EMPTY)
```
