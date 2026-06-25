---
name: server-diagnostics
title: Server Diagnostics & Troubleshooting
description: "Systematic investigation of Linux server issues — memory, CPU, disk, processes, services, Docker, network, SSH, and zombie cleanup. Peel-the-onion approach: quantify first, then drill into the biggest consumer."
category: devops
version: 1.1.0
tags: [devops, server, monitoring, troubleshooting, diagnostics, system-administration]
---

# Server Diagnostics & Troubleshooting

## Guiding Principle: Quantify Before You Drill

Never guess what's using resources. Always start with the broadest measurement, identify the biggest consumer, then drill in. Repeat until the root cause is clear.

```
Layer 1: free -h / df -h / uptime / load → identify resource pressure
Layer 2: ps aux --sort=-%mem / ps aux --sort=-%cpu → find top consumers
Layer 3: systemctl / ss / docker → check services and ports
Layer 4: strace / lsof / iotop → deep dive if needed (rare)
```

---

## Quick Start — The 5-Second Health Check

```bash
echo "=== MEM ==="; free -h
echo "=== DISK ==="; df -h /
echo "=== LOAD ==="; uptime
echo "=== TOP PROC ==="; ps aux --sort=-%mem | head -6
echo "=== ZOMBIES ==="; ps aux | grep 'defunct' | grep -v grep | wc -l
```

If nothing looks alarming here, stop. If something does, follow the relevant section below.

---

## Memory Investigation

```bash
# Quick overview
free -h
swapon --show

# Top memory consumers (RSS)
ps aux --sort=-%mem | head -20

# By process type (hermes-specific)
ps aux | grep hermes | grep -v grep | awk '{sum+=$6} END {printf "Hermes total RSS: %.0f MB\n", sum/1024}'

# Swap offenders
for pid in $(ps aux --sort=-%mem | awk '{print $2}' | head -5); do
  name=$(ps -p $pid -o comm= 2>/dev/null)
  swap=$(grep -E "^Swap:" /proc/$pid/status 2>/dev/null | awk '{print $2}')
  [ -n "$swap" ] && echo "PID $pid ($name): ${swap}KB swap"
done
```

### Hermes-Specific Memory Patterns

| Pattern | Symptom | Action |
|---------|---------|--------|
| Multiple `kanban task` workers | 5+ researcher processes each using 150-200MB | These are dispatched from a board. Check if the board is still valid. Kill orphaned workers with `kill -9 <PID>` for each. |
| Stale zombie processes (`<defunct>`) | ps shows `Zs` status | Zombies don't consume memory, but they clutter ps. Reap with `kill -CHLD <parent_pid>` (send SIGCHLD to init/gateway). If parent is already gone, zombies are reaped by init. |
| Gateway growing over time | Memory climbs during operation | Restart gateway: `kill <PID> && hermes gateway run &` |
| Dashboard consuming 150MB+ | Hermes dashboard process | Normal for dashboard with loaded state. Restart if it creeps past 500MB. |

---

## CPU Investigation

```bash
# Top CPU consumers
ps aux --sort=-%cpu | head -15

# Load average interpretation
# load > core count = bottleneck
nproc  # show core count
cat /proc/loadavg

# Steal time (%st) — CPU stolen by hypervisor for other VMs
# High steal (>20%) means the host is oversold. Your VPS is waiting
# for other tenants' VMs on the same physical machine.
# Check with: top -bn1 | grep '%Cpu'
top -bn1 | grep '%Cpu(s)'
# Look for the 'st' value. If >5%, your provider is overselling.
# On budget providers, 30-50% st during peak is common.
# Steal != your fault — it's the hypervisor. Nothing you can fix
# except migrating to a less oversold provider.
# Mitigation: offload CPU-heavy work (Chrome browsing, large builds)
# to a second VPS to reduce steal-time contention.

# Per-process threads (high CPU but single-thread bound?)
cat /proc/<PID>/status | grep Threads
```

---

## Disk Investigation

```bash
# Overall usage
df -h /
du -sh /var/log/
du -sh ~/.hermes/

# Largest directories in Hermes
du -sh ~/.hermes/*/ | sort -rh | head -10

# Find corrupted/missing DBs (empty tables)
python3 -c "
import sqlite3, os, glob
for db in glob.glob(os.path.expanduser('~/.hermes/**/*.db'), recursive=True):
    try:
        conn = sqlite3.connect(db)
        tables = [r[0] for r in conn.execute('SELECT name FROM sqlite_master WHERE type=\"table\"').fetchall()]
        conn.close()
        if not tables:
            size = os.path.getsize(db)
            if size > 0:
                print(f'CORRUPT/EMPTY: {db} ({size} bytes, 0 tables)')
    except:
        print(f'CANNOT OPEN: {db}')
"
```

---

## Process & Zombie Cleanup

### Finding Zombies

```bash
# Count zombies
ps aux | grep 'defunct' | grep -v grep | wc -l

# List zombies with parent PID
ps aux | grep 'defunct' | grep -v grep | awk '{print $2, $3, $8, $11}'

# Alternative: /proc listing
zombies=$(awk '{if ($3 == "Z") print $1}' <(ps -eo pid,stat,cmd))
```

### Reaping Zombies

```bash
# First, send SIGCHLD to init (PID 1) — reaps most zombies
kill -CHLD 1

# If that doesn't work, find the parent and send SIGCHLD
# Parent of zombie = PPID from ps -l output
for pid in $(ps aux | grep 'defunct' | grep -v grep | awk '{print $2}'); do
    ppid=$(ps -o ppid= -p $pid 2>/dev/null)
    [ -n "$ppid" ] && kill -CHLD $ppid 2>/dev/null
done

# Last resort: kill the parent process (parent may restart)
# kill <parent_pid>
```

### Killing Orphaned Workers

```bash
# Find all kanban workers spawned from deleted boards
ps aux | grep 'kanban task' | grep -v grep

# Bulk kill
ps aux | grep 'kanban task' | grep -v grep | awk '{print $2}' | xargs -r kill -9
```

---

## Service & Port Audit

```bash
# All running systemd services
systemctl list-units --type=service --state=running | head -30

# Listening ports with processes
ss -tlnp

# Check a specific service
systemctl status <service-name> --no-pager | head -10

# Journal for a specific service (last 20 lines)
journalctl -u <service-name> --no-pager -n 20
```

---

## Docker Investigation

```bash
# Running containers
docker ps

# All containers
docker ps -a

# Resource usage
docker stats --no-stream

# Port mappings
docker inspect <container> --format='{{range $p,$_:=.NetworkSettings.Ports}}{{printf "%s -> %s\n" $p (index $_ 0).HostPort}}{{end}}'

# Volumes
docker volume ls
docker inspect <container> --format='{{range .Mounts}}{{printf "%s -> %s\n" .Name .Destination}}{{end}}'

# Disk usage
docker system df
```

---

## SSH & Connectivity Audit

```bash
# SSH key info
ssh-keygen -lf ~/.ssh/id_ed25519
cat ~/.ssh/id_ed25519.pub

# Known hosts
cat ~/.ssh/known_hosts | awk '{print $1}'

# Check if a remote host is reachable and what's listening
timeout 5 nc -zv <host> <port>

# SSH config (if exists)
cat ~/.ssh/config 2>/dev/null || echo "No SSH config"

# Recent SSH sessions
last | head -20

# Failed auth attempts
journalctl -u ssh -n 50 --no-pager | grep "Failed password" | tail -10
```

---

## Hermes-Specific Audit

```bash
# Cron jobs
hermes cron list

# Build session counts
python3 -c "
import sqlite3, os
db = os.path.expanduser('~/.hermes/state.db')
conn = sqlite3.connect(db)
for r in conn.execute('SELECT source, COUNT(*) FROM sessions GROUP BY source'):
    print(f'{r[0]}: {r[1]}')
total = conn.execute('SELECT COUNT(*) FROM sessions').fetchone()[0]
msgs = conn.execute('SELECT COUNT(*) FROM messages').fetchone()[0]
size = os.path.getsize(db)
print(f'Total: {total} sessions, {msgs} msgs ({size/1024/1024:.0f} MB)')
conn.close()
"

# Profile session counts
for p in researcher reviewer writer initiator; do
    db="$HOME/.hermes/profiles/$p/state.db"
    [ -f "$db" ] && python3 -c "
import sqlite3; c=sqlite3.connect('$db')
cnt=c.execute('SELECT COUNT(*) FROM sessions').fetchone()[0]
msgs=c.execute('SELECT COUNT(*) FROM messages').fetchone()[0]
print(f'$p: {cnt} sessions, {msgs} msgs')
c.close()
"
done

# Kanban boards
hermes kanban boards list

# Background processes
echo "=== Gateway ==="
ps aux | grep 'gateway run' | grep -v grep | awk '{printf "PID %s, RSS %.0fMB\n", $2, $6/1024}'

# Dashboard
ps aux | grep 'dashboard' | grep -v grep | awk '{printf "PID %s, RSS %.0fMB\n", $2, $6/1024}'
```

---

## Full Audit (One-Shot)

Run the script for a comprehensive single-pass audit covering everything below in one report:

```bash
bash ~/.hermes/skills/devops/server-diagnostics/scripts/full-audit.sh
```

Output includes: uptime, CPU (cores + model + load), RAM + swap, disk + large files, top processes (by RAM and CPU), listening ports, running + failed services, Docker, cron, users, network interfaces, OS + kernel.

Use this when the user says "audit this VPS" or you need a full health check before diagnosing specific issues.

## Related References & Scripts

### References

| File | When to use |
|------|-------------|
| `references/home-server-hardware.md` | User asks about buying/building a home server, evaluating used PCs, form factors, CPU generations, or budget PC selection |
| `references/browser-offload-ram.md` | User has a second machine available and wants to offload Chrome/Playwright from the main VPS to free RAM |
| `references/opencode-go-provider.md` | Configuring opencode-go (`https://opencode.ai/zen/go/v1`) with Hermes, ZeroClaw, and other OpenAI-compatible tools — model naming, URI quirks, troubleshooting |

### Scripts

| File | When to run |
|------|-------------|
| `scripts/full-audit.sh` | User says "audit this VPS" — comprehensive single-pass health check (hardware, OS, resources, processes, services, network, security)

---

## Pitfalls

| Mistake | Why It's Wrong | Right Way |
|---------|----------------|-----------|
| Killing processes without checking their role | Kanban workers look like junk but are legitimate if the board still exists | Check `hermes kanban boards list` and `hermes kanban stats` before mass-killing |
| `rm -rf` on kanban board while gateway is running | Gateway holds the SQLite DB file handle — the inode persists and gateway keeps dispatching. The directory entry disappears but the board isn't really gone until the gateway closes it. | Kill gateway first, delete board, restart gateway |
| Pruning sessions with `hermes sessions prune --source subagent` | The CLI uses `ended_at` timestamps, but most subagent sessions never get an `ended_at`. It prunes 0 sessions silently. | Use direct SQL against `started_at` column instead (see `references/session-cleanup.md` in deep-study skill) |
| Ignoring swap usage | Swap shows memory pressure that was real even if RAM looks OK now. High swap with low free RAM = past/ongoing pressure. | If swap > 500MB and you have capacity, consider `swapoff -a && swapon -a` to clear stale swap after fixing the root cause |
| Checking only `%MEM` column | RSS (resident set size) is what matters for actual RAM pressure. `%MEM` is proportion of total RAM, which can mislead on machines with different amounts of RAM. | Use `ps aux --sort=-%mem` and look at RSS (6th column, in KB) |

---

## RAM Cleanup Procedure

Use when the user asks "clean the RAM" or free RAM is low (<500MB available) and swap is high (>500MB).

### Step 1 — Diagnose

```bash
echo "=== RAM ==="; free -h
echo "=== SWAP ==="; swapon --show
echo "=== TOP PROCESSES ==="; ps aux --sort=-%mem | head -15
echo "=== LISTENING PORTS ==="; ss -tlnp
echo "=== SERVICES ==="; systemctl list-units --type=service --state=running | head -30
echo "=== DOCKER ==="; docker ps 2>/dev/null
```

### Step 2 — Check for Browser Offload Opportunity

If the VPS is running Chrome/Playwright (common with Hermes agent-browser), check if it can be offloaded:

```bash
# Is Chrome running locally?
ps aux | grep -i "chrome\|chromium\|agent-browser" | grep -v grep

# How much RAM is Chrome using?
ps aux | grep -i "chrome\|chromium\|agent-browser" | grep -v grep | awk '{sum+=$6} END {printf "Chrome total RSS: %.0f MB\n", sum/1024}'

# If 300+ MB and a second machine is available, offload it
# See references/browser-offload-ram.md for setup
```

Offloading Chrome to a second VPS can free **~1.3 GB RAM** on the main server.

### Step 3 — Identify Stoppable Services

Check each running service against what the user actually needs:

| Service | Usually safe to stop? | Frees |
|---|---|---|
| Apache (`apache2`) | ✅ If Docker serves port 80 instead | ~150-200 MB (8+ workers) |
| Docker containers | ✅ If project is graded/finished | Varies (DB + web containers) |
| Snapd | ✅ If not using snap packages | ~25 MB |
| Fail2ban | ⚠️ Keep — SSH security | ~28 MB |

**Key check:** Before stopping Apache, verify who owns port 80:
```bash
ss -tlnp | grep :80
```
If Docker owns port 80, Apache processes are idle and can be stopped.

### Step 3 — Execute Cleanup

```bash
# 1. Stop unused services
systemctl stop <service> && systemctl disable <service>

# 2. Stop Docker containers (preserve for restart)
docker stop <container>

# 3. Drop kernel caches (always safe)
sync && echo 3 > /proc/sys/vm/drop_caches

# 4. Reclaim swap (only if available RAM > swap used)
swapoff -a && swapon -a
```

### Step 4 — Verify

```bash
echo "=== AFTER ==="
free -h
echo "Swap used: $(cat /proc/swaps | tail -1 | awk '{print $4}')"
ps aux --sort=-%mem | head -10
```

### Pitfalls

| Mistake | Why | Right way |
|---------|-----|-----------|
| `swapoff -a` without checking available RAM | If available RAM < swap used, the kernel spends minutes swapping pages back under memory pressure, potentially OOM-killing processes | Check `free -h` first — available must be > swap used |
| Stopping Docker without checking volume mounts | Docker volumes with important data won't be cleaned up on stop. Container can be restarted but user may forget the compose config. | Check volumes with `docker inspect <container>` first. Note the mount paths so user can restart. |
| Dropping caches then immediately complaining about CPU | The kernel re-caches fresh data from disk, causing a brief CPU spike as it reads inode/dentry info | Wait 30-60s, then re-check. The cache rebuild is normal and healthy. |
