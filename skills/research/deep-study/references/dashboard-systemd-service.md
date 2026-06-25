# Dashboard Systemd Service

The Hermes dashboard can be set up as a persistent systemd service so it:
- Auto-starts on boot
- Survives `hermes gateway restart` (separate systemd unit)
- Respaws if it crashes (Restart=always)
- Binds to `0.0.0.0` for network access

## Service File

**`/etc/systemd/system/hermes-dashboard.service`:**
```ini
[Unit]
Description=Hermes Agent Dashboard - Web UI
After=network.target

[Service]
Type=simple
User=root
Environment=HOME=/root
ExecStart=/usr/local/bin/hermes dashboard --host 0.0.0.0 --port 9119 --insecure --skip-build
Restart=always
RestartSec=5

[Install]
WantedBy=default.target
```

## Commands

```bash
# Enable (auto-start on boot)
systemctl enable hermes-dashboard

# Start immediately
systemctl start hermes-dashboard

# Status
systemctl status hermes-dashboard

# Restart
systemctl restart hermes-dashboard

# Stop
systemctl stop hermes-dashboard

# View logs
journalctl -u hermes-dashboard -n 50 --no-pager
```

## Flags Explained

| Flag | Purpose |
|---|---|
| `--host 0.0.0.0` | Bind to all interfaces (not just localhost) |
| `--port 9119` | Default dashboard port |
| `--insecure` | Required for non-localhost binding (DANGEROUS — exposes API keys on network) |
| `--skip-build` | Skip npm web UI build — use existing prebuilt dist |

## Notes

- `hermes dashboard --stop` kills all running dashboard processes
- The `--isolated` flag runs a dashboard scoped to a specific profile
- Dashboard does NOT require gateway to be running — it's a standalone service
- On `hermes update`, restart the dashboard: `systemctl restart hermes-dashboard`
