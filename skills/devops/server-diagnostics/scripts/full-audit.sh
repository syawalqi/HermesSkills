#!/usr/bin/env bash
# full-audit.sh — Comprehensive one-shot VPS audit
# Part of server-diagnostics skill
# Run: bash full-audit.sh
# Covers: hardware, OS, resources, processes, services, network, security

set -e

echo "============================================"
echo "  FULL VPS AUDIT — $(date '+%Y-%m-%d %H:%M:%S %Z')"
echo "============================================"
echo ""

# --- UPTIME & LOAD ---
echo "--- UPTIME ---"
uptime
echo ""

# --- CPU ---
echo "--- CPU ---"
echo "Cores: $(nproc)"
grep "model name" /proc/cpuinfo | head -1 | cut -d: -f2- | xargs
echo "Load: $(cat /proc/loadavg)"
echo ""

# --- MEMORY ---
echo "--- MEMORY ---"
free -h
echo ""

# --- SWAP ---
echo "--- SWAP ---"
swapon --show 2>/dev/null || echo "No swap"
echo ""

# --- DISK ---
echo "--- DISK ---"
df -h / 2>/dev/null | awk 'NR==1 || /^\//'
echo ""

# --- LARGE FILES (>100MB) ---
echo "--- LARGE FILES (>100MB) ---"
find /root -maxdepth 4 -type f -size +100M -exec ls -lh {} \; 2>/dev/null | sort -k5 -h || echo "(none)"
echo ""

# --- /tmp ---
echo "--- /tmp SIZE ---"
du -sh /tmp 2>/dev/null
echo ""

# --- TOP PROCESSES (by RAM) ---
echo "--- TOP PROCESSES (by RSS) ---"
ps aux --sort=-%mem 2>/dev/null | head -12
echo ""

# --- TOP PROCESSES (by CPU) ---
echo "--- TOP PROCESSES (by CPU) ---"
ps aux --sort=-%cpu 2>/dev/null | head -8
echo ""

# --- LISTENING PORTS ---
echo "--- LISTENING PORTS ---"
ss -tlnp 2>/dev/null || netstat -tlnp 2>/dev/null
echo ""

# --- RUNNING SERVICES ---
echo "--- SYSTEMD SERVICES (running) ---"
systemctl list-units --type=service --state=running --no-pager --no-legend 2>/dev/null | awk '{print "  🟢 " $1}' || echo "  (no systemd)"
echo ""

# --- FAILED SERVICES ---
echo "--- FAILED SERVICES ---"
fails=$(systemctl list-units --type=service --state=failed --no-pager --no-legend 2>/dev/null)
if [ -z "$fails" ]; then
  echo "  ✅ None"
else
  echo "$fails" | awk '{print "  ❌ " $1}'
fi
echo ""

# --- DOCKER ---
echo "--- DOCKER ---"
if command -v docker &>/dev/null; then
  docker ps 2>/dev/null || echo "  Docker not running"
else
  echo "  (not installed)"
fi
echo ""

# --- CRON ---
echo "--- CRON JOBS (root) ---"
crontab -l 2>/dev/null | grep -v '^#' | grep -v '^$' | head -10 || echo "  (none)"
echo ""

# --- USERS WITH SHELL ---
echo "--- USERS WITH SHELL ACCESS ---"
cat /etc/passwd 2>/dev/null | grep -E "bash|sh$" | cut -d: -f1 || echo "  (no /etc/passwd)"
echo ""

# --- NETWORK ---
echo "--- NETWORK INTERFACES ---"
ip -4 addr show 2>/dev/null | grep inet | awk '{print "  " $2, $NF}' || ifconfig 2>/dev/null | grep inet | head -5
echo ""

# --- KERNEL & OS ---
echo "--- OS ---"
cat /etc/os-release 2>/dev/null | head -3
echo ""
echo "--- KERNEL ---"
uname -a
echo ""

echo "============================================"
echo "  AUDIT COMPLETE"
echo "============================================"
