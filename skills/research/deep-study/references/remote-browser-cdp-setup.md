# Remote Browser (CDP) Setup

Offload Chrome renderers to a second VPS to reclaim ~1.8GB RAM on the main Hermes host.

## Architecture

```
VPS1 (main)                         VPS2 (browser)
┌─────────────────────┐            ┌──────────────────┐
│  Hermes Agent       │   CDP      │  Headless Chrome  │
│  (researcher profile)│◄─────────►│  --remote-debug   │
│  cdp_url:           │  WebSocket │  --port=9222      │
│  http://vps2:9222   │            │                   │
│                     │            │  playwright deps   │
│  → Zero Chrome      │            │                   │
│  → Saves ~1.8GB RAM │            │  1-2GB RAM needed  │
└─────────────────────┘            └──────────────────┘
```

## NAT VPS workaround: Chrome binds to 127.0.0.1 only

**Important finding on Chromium 149+ (Debian 12):** Chrome ignores both `--remote-debugging-address=0.0.0.0` and `--remote-debugging-port=0.0.0.0:9222` — it always binds to `127.0.0.1:9222` (or `[::1]:9222` if IPv4 loopback is taken). You cannot make Chrome listen on all interfaces directly.

**Solution:** Use `socat` as a TCP proxy on VPS2 that binds to `0.0.0.0` and forwards to Chrome's loopback port.

If VPS2 has no public IP (NAT VPS — only SSH port forwarded), use an **SSH reverse tunnel** to forward Chrome back to VPS1's loopback. No ports need to be opened publicly.

```
VPS1 (main Hermes)                  VPS2 (NAT, no public port)
┌────────────────────┐              ┌──────────────────────────┐
│  Hermes Agent       │             │  Chrome (127.0.0.1:9222) │
│  cdp_url:           │             │  socat (0.0.0.0:9223)   │
│  http://localhost:  │  ◄─SSH ───  │     ↕ proxy to 9222      │
│  9222               │  tunnel    │                          │
│                     │  (-R)      │  autossh -R 9222:localhost│
│  → Zero local       │             │    :9222 root@VPS1      │
│    Chrome ✓         │             │                          │
└────────────────────┘              └──────────────────────────┘
```

## VPS2 Setup (Debian 12 / Ubuntu)

### 1. Install Chromium + tooling

```bash
# Debian 12 (bookworm) — chromium package is available in apt
sudo apt update
sudo apt install -y chromium socat autossh

# System dependencies for headless Chrome
sudo apt install -y ca-certificates fonts-liberation \
  libappindicator3-1 libatk-bridge2.0-0 libatk1.0-0 \
  libnspr4 libnss3 libxcomposite1 libxdamage1 \
  libu2f-udev libvulkan1

# Verify binary path (Debian 12 = chromium, Ubuntu = chromium-browser)
which chromium
chromium --version  # e.g. Chromium 149.0.7827.155
```

### 2. Create systemd service for Chrome

```ini
# /etc/systemd/system/chrome-remote.service
[Unit]
Description=Headless Chrome for Remote Debugging
After=network.target

[Service]
ExecStart=/usr/bin/chromium --headless \
  --remote-debugging-port=9222 \
  --no-sandbox --disable-gpu \
  --disable-dev-shm-usage \
  --disable-software-rasterizer
Restart=always
RestartSec=10
User=root

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now chrome-remote.service
sudo systemctl status chrome-remote.service
```

### 3. Create socat proxy (binds to 0.0.0.0:9223 → 127.0.0.1:9222)

Since Chrome only binds to `127.0.0.1`, socat provides external access:

```ini
# /etc/systemd/system/chrome-socat.service
[Unit]
Description=Forward port 9223 to Chrome remote debugging (9222)
After=chrome-remote.service
Requires=chrome-remote.service

[Service]
ExecStart=/usr/bin/socat TCP-LISTEN:9223,fork,reuseaddr TCP:127.0.0.1:9222
Restart=always
RestartSec=5
User=root

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now chrome-socat.service
```

## SSH Reverse Tunnel Setup (NAT VPS)

When VPS2 has no public IP reachable from VPS1 (only SSH port forwarded by the provider), use an SSH reverse tunnel. VPS2 initiates the tunnel back to VPS1, making Chrome available at `localhost:9222` on VPS1.

### 5. Generate SSH key for tunnel (on VPS2)

```bash
# On VPS2
ssh-keygen -t ed25519 -f /root/.ssh/id_tunnel -N ''
cat /root/.ssh/id_tunnel.pub
# Copy this public key
```

### 6. Add key to VPS1's authorized_keys (on VPS1)

```bash
# On VPS1
echo 'ssh-ed25519 AAAAC3... copied key' >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
```

### 7. Test SSH from VPS2 → VPS1 (on VPS2)

```bash
# On VPS2 — use the tunnel-specific key, force publickey auth
ssh -i /root/.ssh/id_tunnel \
  -o PreferredAuthentications=publickey \
  -o StrictHostKeyChecking=no \
  root@VPS1_IP 'echo SSH_OK'
# → Should print SSH_OK
```

### 8. Create autossh tunnel service (on VPS2)

`autossh` auto-reconnects the tunnel if it drops (due to network flakiness, VPS1 restart, etc.):

```ini
# /etc/systemd/system/chrome-tunnel.service
[Unit]
Description=Reverse tunnel Chrome 9222 to main VPS
After=network.target chrome-remote.service
Requires=chrome-remote.service

[Service]
ExecStart=/usr/bin/autossh -M 0 \
  -o ServerAliveInterval=30 \
  -o ServerAliveCountMax=3 \
  -o ExitOnForwardFailure=yes \
  -o StrictHostKeyChecking=no \
  -i /root/.ssh/id_tunnel \
  -N -R 9222:localhost:9222 \
  root@VPS1_IP
Restart=always
RestartSec=10
User=root

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now chrome-tunnel.service
journalctl -u chrome-tunnel.service --no-pager -n 10
```

### 9. Verify tunnel works (on VPS1)

On VPS1, the tunnel should be listening:

```bash
ss -tlnp | grep 9222
# → LISTEN 127.0.0.1:9222  (owned by sshd)
```

**Important:** Chrome's CDP works through SSH tunnels with Playwright's CDP client (`agent-browser`, Playwright), but **raw `curl` HTTP requests return empty responses** — this is normal. Always test with Playwright's tooling:

```bash
# ✅ This test works — Playwright CDP client handles the tunnel
npx agent-browser --cdp http://127.0.0.1:9222 navigate https://example.com

# ❌ This test fails with empty reply — harmless, curl can't speak CDP
curl http://127.0.0.1:9222/json/version
# → "Empty reply from server" — IGNORE this
```
## VPS1 Configuration

### 10. Set cdp_url in researcher profile ONLY

**CRITICAL: Only the `researcher` profile needs `cdp_url`.** The main Hermes profile (`~/.hermes/config.yaml`) should have `cdp_url: ''` — it mostly uses web search/extract via API calls, not a full browser. Setting it globally wastes the CDP tunnel adds unnecessary network hops, and creates a silent dependency on the VPS2 tunnel for every session.

When using SSH reverse tunnel (Chrome available at `localhost:9222` on VPS1):

```yaml
# ~/.hermes/profiles/researcher/config.yaml  ← ONLY this file
browser:
  cdp_url: 'http://127.0.0.1:9222'
  inactivity_timeout: 120
  command_timeout: 30
  # All other settings remain as-is
```

**When using direct connection** (VPS2 has public IP + port 9222 exposed):

```yaml
# ~/.hermes/profiles/researcher/config.yaml  ← ONLY this file
browser:
  cdp_url: 'http://VPS2_IP:9222'
  inactivity_timeout: 120
  command_timeout: 30
  # All other settings remain as-is
```

### 11. Restart gateway

```bash
hermes gateway restart
```

If the gateway blocks restart (common when running inside a gateway session), schedule a delayed kill from a background terminal:

```bash
sleep 2 && kill -9 $(pgrep -f "hermes.*gateway run")
```

### 12. Verify from researcher session

Start a quick test:

```bash
hermes -p researcher --toolsets browser,terminal \
  chat -q "navigate to https://example.com and tell me the title"
```

Check VPS2 Chrome's active connections:

```bash
# On VPS2
curl http://localhost:9222/json
# Should list 1+ active WebSocket connections from VPS1
```

Check VPS1's memory:

```bash
free -h
# Should show ~1-1.5GB less usage than before
ps aux | grep chrome | wc -l
# Should be 0 (was ~8 before)
```

## Security Notes

- **SSH reverse tunnel** (this guide's primary approach) is the **most secure option** — no ports are opened on either VPS. Chrome listens only on 127.0.0.1, and the SSH tunnel is encrypted and authenticated via SSH keys.
- **Do NOT expose Chrome DevTools port to the public internet** — it gives full browser control (pages, cookies, filesystem) to anyone who connects. If you must use a direct connection, restrict to VPS1's IP only via firewall.
- For direct connections between VPSes in the same datacenter, use a private network IP if available (lower latency, no public exposure).
- For cross-datacenter setups, WireGuard between VPS1 and VPS2 provides an encrypted private network with lower overhead than SSH tunnels.

## Resource Estimate

| VPS2 SKU | RAM | Chrome instances | Monthly cost | Real-world tested? |
|----------|-----|-----------------|-------------|-------------------|
| 1-core / 1GB NAT (e.g. Lingzhi) | 1GB | 1 concurrent | ~$3-5 | ✅ **Tested** — 286Mi idle, 547Mi peak under 10 concurrent researcher subagents |
| Hetzner CX22 | 2GB | 1-2 concurrent | ~€3.49 | Untested, but comfortably above 1GB proving ground |
| DO Basic | 1GB | 1 concurrent | $6 | Untested |
| DO Premium Intel | 2GB | 2-3 concurrent | $12 | Untested |

### Real-world validation (1GB VPS, Debian 12, Chromium 149)

Tested on a NAT VPS with 1 core, 1GB RAM, OpenVZ/venet0, SSH-only access (port 30033):

| Metric | Idle | Under load (10 research subagents) |
|--------|:----:|:----------------------------------:|
| RAM used | 286Mi | 547Mi |
| CPU load | 0.15 | 1.30 (single core) |
| Chrome processes | ~10 sub-procs (normal for headless) | Same — multi-process Chrome |
| Swap | 0 / 1GB | 0 / 1GB (never touched) |
| Services status | chrome-remote 🟢 socat 🟢 tunnel 🟢 | All stable |

**Key takeaway:** 1GB RAM is sufficient for moderate research loads. The main VPS freed ~1.4GB RAM (2.7Gi → 1.3Gi used) and Chrome processes went from 8 → 0 (main VPS). Only consider 2GB+ if you need concurrent heavy rendering (multiple simultaneous page screenshots).

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| Chrome won't bind to 0.0.0.0 | Chromium 149+ ignores `--remote-debugging-address` flag — always binds to 127.0.0.1 only | Use socat as proxy: `socat TCP-LISTEN:9223,fork,reuseaddr TCP:127.0.0.1:9222` |
| `curl http://localhost:9222/json/version` returns empty/ reset through SSH tunnel | Chrome CDP HTTP endpoint doesn't work over SSH tunnels with raw HTTP tools — Playwright's CDP client handles it differently | **Ignore curl failures.** Test with `npx agent-browser --cdp http://localhost:9222 navigate https://example.com` instead |
| **`ss -tlnp` shows `sshd` listening on port 9222, not `chrome`** | This is **expected for SSH reverse tunnels.** The `sshd` process owns the listener on VPS1's side — when a connection arrives, it forwards through the encrypted tunnel to Chrome on VPS2. The Chrome process itself is only visible via `ps` on VPS2. | No action needed. Verify Chrome is running on VPS2: `ssh VPS2 'systemctl is-active chrome-remote'`. Verify tunnel works: `npx agent-browser --cdp http://localhost:9222 navigate https://example.com` on VPS1. |
| Researcher says "browser not available" | Chrome on VPS2 crashed | Check `systemctl status chrome-remote.service`. Restart: `systemctl restart chrome-remote.service`. Also restart socat: `systemctl restart chrome-socat.service`. |
| Browser actions much slower | Network latency between VPS1→VPS2 | Ping VPS2 from VPS1. Should be <20ms on same-region datacenter. If >50ms, research will feel sluggish. SSH tunnel adds negligible overhead vs OpenVPN/WireGuard. |
| `cdp_url` seems ignored | Config not reloaded after change | Restart gateway: `hermes gateway restart`. The browser tool initializes on agent start — existing researcher sessions keep their old config. Only new sessions use the new URL. |
| Chrome starts but crashes instantly | Out of RAM on VPS2 | Add swap: `fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile`. Also try `--disable-dev-shm-usage` flag (already in systemd unit above). |
| Tunnel won't establish | SSH key not set up correctly on VPS1, or VPS1 IP changed | Test manually: `ssh -i /root/.ssh/id_tunnel root@VPS1_IP`. Fix authorized_keys on VPS1. Check `journalctl -u chrome-tunnel.service` for error details. |
| Multiple researcher processes creating duplicate Chrome tabs | Normal — each researcher session opens its own tab via CDP. Chrome handles multiple concurrent tabs. | No action needed. Chrome on VPS2 manages tab lifecycle. Tabs auto-close when the researcher finishes. |
