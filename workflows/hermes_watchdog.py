#!/usr/bin/env python3
"""Hermes Agent watchdog — fetch upstream commits, compare local state, produce summary."""
import subprocess, sys
from datetime import datetime, timedelta, timezone

REPO = "/usr/local/lib/hermes-agent"
WIB = timezone(timedelta(hours=7))

# Watchlist — commits mentioning these get flagged
WATCH = [
    "profile", "gateway", "telegram", "skills", "memory",
    "cron", "kanban", "delegation", "session", "compression",
    "provider", "approvals", "slash command", "config",
    "webui", "api_server", "soul",
]

def run(cmd, cwd=REPO):
    return subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)

# Fetch upstream
fetch = run("git fetch origin 2>&1")
if fetch.returncode != 0:
    print(f"⚠️ Fetch failed: {fetch.stderr.strip()}")
    sys.exit(0)

# Commits from last 24h
since = (datetime.now(WIB) - timedelta(hours=24)).strftime("%Y-%m-%d")
log = run(f'git log origin/main --since="{since}" --oneline --no-merges 2>&1')
commits = [l for l in log.stdout.strip().split("\n") if l]

# How far behind
behind = run("git rev-list --count HEAD..origin/main 2>&1")
behind_n = int(behind.stdout.strip()) if behind.stdout.strip().isdigit() else 0

# Local dirty files
dirty = run("git diff --name-only 2>&1")
dirty_files = [f for f in dirty.stdout.strip().split("\n") if f]

today = datetime.now(WIB).strftime("%d %b %Y")

# Build output
lines = []
lines.append(f"📦 Hermes Agent — Daily Update")
lines.append(f"📅 {today}")
lines.append("")

if not commits:
    lines.append("No new commits in the last 24h.")
else:
    # Summary
    lines.append(f"{len(commits)} commit(s) landed.")

    # Show watchlist hits first (most important)
    flagged = [(c, [kw for kw in WATCH if kw.lower() in c.lower()]) for c in commits if any(kw.lower() in c.lower() for kw in WATCH)]
    if flagged:
        lines.append("")
        lines.append("🔍 Watchlist hits:")
        for c, matched in flagged[:10]:  # cap at 10
            lines.append(f"  • {', '.join(matched[:3])}: {c[:100]}")
        if len(flagged) > 10:
            lines.append(f"  ... and {len(flagged)-10} more watchlist matches")

    # Show a few non-watchlist commits
    other = [c for c in commits if not any(kw.lower() in c.lower() for kw in WATCH)]
    if other:
        lines.append("")
        lines.append("📋 Other notable:")
        for c in other[:5]:
            lines.append(f"  {c[:100]}")
        if len(other) > 5:
            lines.append(f"  ... and {len(other)-5} more")


# Status
lines.append("")
if behind_n > 0:
    lines.append(f"⚠️ Hermes is {behind_n} commit(s) behind origin/main.")
    if behind_n >= 10:
        lines.append("   Consider updating soon — large gap accumulating.")
else:
    lines.append("✅ Hermes is up to date with origin/main.")

if dirty_files:
    lines.append(f"📝 Local modifications ({len(dirty_files)} files):")
    for f in dirty_files[:5]:
        lines.append(f"   {f}")
    if len(dirty_files) > 5:
        lines.append(f"   ... and {len(dirty_files)-5} more")

lines.append("")
lines.append("— hermes-watchdog")

# SILENT when nothing to report (no new commits AND up to date)
if not commits and behind_n == 0:
    sys.exit(0)  # empty stdout = silent delivery

print("\n".join(lines))
