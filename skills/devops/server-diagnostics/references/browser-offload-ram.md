# Offloading Browser (Chrome/Playwright) to Save RAM

When Chrome/Playwright runs on the same VPS as Hermes, it can consume 300-600+ MB of RAM (Chromium itself + agent-browser wrapper). On memory-constrained VPS (3-4 GB), this is significant.

## Pattern: Remote Chrome via CDP URL

Offload Chrome to a second machine (another VPS, old laptop, Raspberry Pi) by configuring Hermes to connect to a remote Chrome instance via the Chrome DevTools Protocol (CDP).

### Setup on remote machine (e.g. second VPS, Linux)

```bash
# Install Chromium
apt update && apt install -y chromium

# 1. Run Chrome in headless mode with remote debugging
chromium --headless --remote-debugging-port=9222 --no-sandbox --disable-gpu &

# 2. Expose port via SSH reverse tunnel (from remote → main VPS)
# On remote VPS:
autossh -R 9222:localhost:9222 root@<MAIN_VPS_IP>

# 3. Or expose directly with socat (if security not a concern)
socat TCP-LISTEN:9223,fork TCP:localhost:9222
```

### Configure Hermes (main VPS)

In `~/.hermes/config.yaml`:
```yaml
browser:
  cdp_url: "http://127.0.0.1:9222"  # points to SSH tunnel back to main VPS
```

Also set in each profile that uses browser:
```yaml
browser:
  cdp_url: "http://127.0.0.1:9222"
```

### Profile-specific CDP — Don't Give Everyone a Browser

Only profiles that actually need browser tools should have `cdp_url` set. The main Hermes agent rarely needs a browser (text tools like `web_search` and `web_extract` suffice for most work). Setting `cdp_url` on a profile that doesn't need it wastes the remote tunnel and adds unnecessary dependency.

**Recommended split:**

| Config | cdp_url | Why |
|--------|---------|-----|
| Main Hermes (`~/.hermes/config.yaml`) | `''` (empty) | Uses text-based web tools, rarely needs a browser |
| Researcher (deep study) | `http://127.0.0.1:9222` | Subagents navigate dynamic websites for research |
| Writer, Reviewer, Initiator | `''` (empty) | Don't need browser tools |

**To verify which profiles have CDP set:**
```bash
grep -r cdp_url ~/.hermes/config.yaml ~/.hermes/profiles/*/config.yaml
```

### Verify

```bash
# After Chrome starts on remote, check from main VPS:
curl -s http://127.0.0.1:9222/json/version | python3 -m json.tool

# Navigate to a page through the tunnel:
browser_navigate(url="https://example.com")
```

### RAM Savings

| Before | After | Saved |
|--------|-------|-------|
| ~2.5-3.2 GB (incl. Chrome) | ~1.3-1.9 GB | **~1.3 GB** |

### Pitfalls

- **SSH tunnel flakiness**: Set `ServerAliveInterval=30` and `ServerAliveCountMax=3` in autossh to prevent timeouts
- **CDP not raw HTTP**: `curl http://127.0.0.1:9222/json/version` works, but direct HTTP GET to other paths may fail — CDP uses WebSocket for page interactions
- **Resource on remote**: 1 GB RAM + 1 core is sufficient for Chromium (peak ~550 MB used)
- **NAT VPS works fine**: Remote VPS doesn't need a public IP — SSH reverse tunnel handles it
- **Systemd services for reliability**: Wrap Chrome + socat + tunnel in `Restart=always` services
