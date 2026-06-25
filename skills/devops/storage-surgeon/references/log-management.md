# Log Management Techniques

## Problem
Log files accumulate relentlessly. Simply deleting all `.log` files loses the **recent context** that's useful for debugging ongoing issues. The best approach is:

1. **Remove old rotated logs** (`.log.1`, `.log.2.gz`, etc.) — these are closed archives
2. **Truncate oversized active logs** — keep the last 512KB of current `.log` files so recent activity survives

## Commands

### Remove rotated logs (safe)
```bash
# All rotated log files (by extension pattern)
find /root/.hermes -name "*.log.*" -type f -delete 2>/dev/null
find /root/.hermes/profiles -name "*.log.*" -type f -delete 2>/dev/null

# Or by age (>7 days, regardless of name)
find /root/.hermes -name "*.log" -type f -mtime +7 -delete 2>/dev/null
```

### Truncate oversized active logs (preserves recent context)
```bash
# Keep only the last 512KB of any .log file exceeding 1MB
for f in $(find /root/.hermes -name "*.log" -type f 2>/dev/null); do
  size=$(stat -c%s "$f" 2>/dev/null || echo 0)
  if [ "$size" -gt 1048576 ]; then
    tail -c 524288 "$f" > "$f.tmp" && mv "$f.tmp" "$f"
    echo "Truncated $f (was $(($size/1024/1024))MB → 512KB)"
  fi
done
```

### Check current log sizes
```bash
find /root/.hermes -name "*.log" -o -name "*.log.*" 2>/dev/null | xargs du -sh 2>/dev/null | sort -rh | head -20
```

## Pitfalls

| Mistake | Why | Right way |
|---------|-----|-----------|
| `rm -f /root/.hermes/logs/*.log` | Kills active logs the gateway is writing to. The gateway may crash or lose file handles. | Use truncation (tail -c) on active logs, delete only rotated `.log.N` archives |
| `find -delete` without `-type f` | Can match directories named `*.log` | Always include `-type f` |
| Deleting kanban task logs while kanban is running | The gateway may hold open file descriptors — inode stays alive, disk isn't freed until gateway restarts | Restart gateway after bulk log cleanup: `hermes gw restart` |
