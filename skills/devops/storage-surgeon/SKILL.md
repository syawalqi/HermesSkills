---
name: storage-surgeon
description: >
  Scan the file system to find wasted storage: large files, duplicates, stale files,
  cache bloat, orphaned node_modules and Python venvs, log files, and Windows-specific
  junk (Update cache, Temp folders, Recycle Bin, crash dumps, browser caches, Shadow
  Copies). Works on Linux, macOS, WSL, and native Windows via PowerShell. Uses parallel
  subagent scanning. NEVER deletes anything without explicit user approval — always
  follows Propose — Confirm — Execute order.
risk: low
source: custom
date_added: '2026-05-22'
trigger_phrase: >
  free up space, disk full, what's taking up space, find duplicates, clean my computer,
  clear cache, junk files, storage cleanup, C drive full, clear temp, Windows bloat
---

## Use this skill when

- User asks to free up disk space, find what's using storage, clean junk files
- User reports "disk full" or "C drive full" errors
- User wants to find duplicate files across directories
- User wants to clear system/application caches
- User mentions Windows bloat, update cache, or temp file cleanup
- User is on WSL and wants to scan both Linux and Windows drives

## Do not use this skill when

- User wants to delete specific known files (just use bash directly)
- User asks about file organization without mentioning storage waste
- Task is about data backup strategy (different concern)
- User explicitly says "don't delete anything" or "read-only audit"

## Reference Files
- `references/windows-powershell.md` — Full PowerShell commands for native Windows scanning and cleanup. Load when running on Windows or WSL.
- `references/log-management.md` — Log truncation and rotation strategy: keep recent context, remove rotated archives.

## Workflow

### Phase 1 — Triage Interview

Ask the user:

1. **Platform:**
   - **WSL** — scan WSL home + Windows drives via `/mnt/c/`, `/mnt/d/`
   - **Linux / macOS** — pure bash
   - **Windows (native)** — PowerShell only

2. **Root path to scan** — default: `~` (Linux/WSL) or `C:\Users\<name>` (Windows)

3. **What to hunt for:**
   - Large files (>100MB / >500MB / >1GB)
   - Duplicate files
   - Stale files (not accessed in 6+ months or 1+ year)
   - Cache & temp files
   - Package manager caches (npm, pip, conda, apt, winget, choco)
   - Empty directories
   - Log files
   - Old Downloads folder
   - Orphaned `node_modules` / Python venvs / `__pycache__`
   - **Windows-specific** (if applicable):
     - Windows Update leftovers (`SoftwareDistribution\Download`)
     - Windows Temp folders (`%TEMP%`, `C:\Windows\Temp`)
     - Recycle Bin
     - Windows Error Reporting dumps
     - Prefetch files
     - Browser caches (Chrome, Edge, Firefox)
     - Shadow Copies / System Restore points
     - Orphaned app installs (`%LocalAppData%\Programs`)
     - Store app cruft (`%LocalAppData%\Packages`)

4. **Paths to exclude** — e.g., external drives, active project folders

**When user says "everything":** skip the full interview and use these defaults:
- Platform: inferred from OS hint / `uname`
- Root path: `/` (full FS) for scans that don't risk timeout; user-writable paths (`/root`, `/var`, `/opt`, `/home`, `/tmp`) for slow scans (duplicates)
- Hunt: all categories
- Exclusions: none

Confirm explicitly before Phase 2 anyway — "Scanning whole VFS with all categories, OK?"

Confirm before Phase 2.

### Phase 2 — Parallel Subagent Scanning

Spawn separate bash tool calls per category — run in parallel, merge results.

---

For **native Windows** (PowerShell), see `references/windows-powershell.md`.

#### 🐧 BASH COMMANDS (Linux / macOS / WSL)

**Disk Overview:**
```bash
df -h 2>/dev/null
du -sh <PATH>/* 2>/dev/null | sort -rh | head -30
```

**Large Files:**
```bash
find <PATH> -type f -size +100M \
  -not -path "*/proc/*" -not -path "*/sys/*" -not -path "*/dev/*" \
  -not -path "*/snap/*" -not -name "swapfile" -not -name ".swap*" \
  2>/dev/null | xargs -I{} du -sh {} 2>/dev/null | sort -rh | head -50
```

> Note: swapfiles (>1GB) show up here — they're expected, not waste. The exclusion above filters them out by name. If scanning `/`, add `-not -path "*/snap/*"` to skip snap mountpoints.

**Duplicate Files (size-filtered, hash only same-size groups):**
> ⚠️ **TIMEOUT RISK**: Scanning `/` (root) for duplicates is extremely slow — md5sum on thousands of files across the full tree can exceed tool timeout (120s). **Recommended**: scope to user-writable paths (`/root`, `/var`, `/opt`, `/home`, `/tmp`) or use `-not -path "*/snap/*"` exclusions. For full-system scans, skip duplicates entirely or use a subagent.

```bash
find <PATH> -type f -not -empty -size +1k \
  -not -path "*/proc/*" -not -path "*/sys/*" -not -path "*/dev/*" \
  -not -path "*/snap/*" 2>/dev/null -printf "%s\t%p\n" | \
  sort -t$'\t' -k1,1n | \
  awk -F'\t' '
    function process_group() {
      if (cnt <= 1) { return }
      for (i = 1; i <= cnt; i++) {
        cmd = "md5sum \"" group[i] "\" 2>/dev/null"
        cmd | getline hashline
        close(cmd)
        print hashline
      }
    }
    {
      if ($1 == last_sz) {
        cnt++; group[cnt] = $2
      } else {
        process_group()
        last_sz = $1; cnt = 1; group[cnt] = $2
      }
    }
    END { process_group() }
  ' | \
  sort | \
  awk '{
    if ($1 == last_hash) {
      if (!printed) print prev; print $0; printed = 1
    } else {
      last_hash = $1; prev = $0; printed = 0
    }
  }' | \
  head -80
```

**Summing directory totals (corrected):**  
⚠️ DO NOT use `du -sh` piped to `awk '{sum+=$1}'` — human-readable sizes like "3.8M" are treated as 0 by awk. Use `du -sb` (bytes) instead:

```bash
# Correct way to sum sizes across multiple dirs
find /root -type d -name "__pycache__" 2>/dev/null | \
  while IFS= read -r d; do du -sb "$d" 2>/dev/null; done | \
  awk '{sum+=$1} END {printf "Total __pycache__: %.0f MB\n", sum/1048576}'

# Or show individual sizes + total
find /root -type d -name "__pycache__" 2>/dev/null | \
  while IFS= read -r d; do du -sh "$d" 2>/dev/null; done | \
  sort -rh | head -10
echo "---"
find /root -type d -name "__pycache__" 2>/dev/null | \
  while IFS= read -r d; do du -sb "$d" 2>/dev/null; done | \
  awk '{sum+=$1} END {printf "Total: %.0f MB\n", sum/1048576}'
```

**Stale Files (>365 days):**
```bash
find <PATH> -type f -atime +365 \
  -not -path "*/proc/*" -not -path "*/sys/*" 2>/dev/null \
  | xargs -I{} du -sh {} 2>/dev/null | sort -rh | head -50
```

**Cache & Temp:**
```bash
du -sh ~/.cache/* 2>/dev/null | sort -rh | head -30
du -sh ~/.npm 2>/dev/null
du -sh ~/.cache/pip 2>/dev/null
du -sh ~/.local/share/Trash 2>/dev/null
du -sh /tmp/* 2>/dev/null | sort -rh | head -20
```

**Package Manager Caches:**
```bash
pip cache info 2>/dev/null
du -sh ~/.cache/pip 2>/dev/null
du -sh ~/.npm 2>/dev/null
conda clean --dry-run --all 2>/dev/null || true
du -sh /var/cache/apt/archives 2>/dev/null
```

**Orphaned Dev Artifacts (with package.json guard):**
```bash
# node_modules — only flag if no package.json in parent chain
find <PATH> -type d -name "node_modules" -maxdepth 5 2>/dev/null | \
while IFS= read -r nm_dir; do
  parent=$(dirname "$nm_dir")
  has_pkg=0
  for i in 1 2 3; do
    if [ -f "$parent/package.json" ]; then
      has_pkg=1
      break
    fi
    parent=$(dirname "$parent")
  done
  if [ "$has_pkg" -eq 0 ]; then
    du -sh "$nm_dir" 2>/dev/null
  fi
done | sort -rh | head -20

# Python venvs
# ⚠️ FALSE POSITIVES: This will flag active venvs too (e.g. hermes-agent's
# /usr/local/lib/hermes-agent/venv). Cross-reference with known installations
# before proposing deletion. A venv >500MB used by an active tool is NOT orphaned.
find <PATH> \( -type d -name "venv" -o -type d -name ".venv" -o -type d -name "env" \) \
  2>/dev/null | xargs -I{} du -sh {} 2>/dev/null | sort -rh | head -20

# __pycache__
find <PATH> -type d -name "__pycache__" 2>/dev/null \
  | xargs -I{} du -sh {} 2>/dev/null | sort -rh | head -20
```

**Log Files:**
```bash
find <PATH> -type f \( -name "*.log" -o -name "*.log.*" \) 2>/dev/null \
  | xargs -I{} du -sh {} 2>/dev/null | sort -rh | head -30
```

**Empty Directories:**
```bash
find <PATH> -type d -empty 2>/dev/null | head -50
```

---

### Phase 3 — Diagnosis Report

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 STORAGE SURGEON — DIAGNOSIS REPORT
   Mode: [WSL / Linux / macOS / Windows Native]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Disk overview
  Drive C: 87 GB used / 237 GB total (37% free)

Heavy hitters
  [largest files/dirs with sizes and paths]

Duplicate files
  [grouped pairs — show both paths + sizes]
  Estimated savings: X MB

Stale files (untouched >1 year)
  [list with last-access dates]

Dev bloat
  pip cache:                X MB
  npm cache:                X MB
  Orphaned node_modules:    X GB
  Orphaned Python venvs:    X GB
  __pycache__:              X MB

Empty directories
  [list]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Estimated total savings: ~X GB if all cleared
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

### Phase 4 — Staged Deletion Plan

NEVER run any deletion before the user explicitly picks items.

Group the options by risk level:

**SAFE — Low risk (recreatable or trivial):**
- `safe_pip_cache` — Clear pip cache (~X MB)
- `safe_npm_cache` — Clear npm cache (~X MB)
- `safe_tmp` — Clear /tmp (~X MB) ← Linux/WSL
- `safe_empty_dirs` — Delete empty directories

**MODERATE — Review paths first:**
- `mod_logs` — Delete log files (~X MB)
- `mod_stale` — Delete stale files (~X MB)
- `mod_node_modules` — Delete orphaned node_modules (~X GB)
- `mod_venvs` — Delete orphaned venvs (~X GB)

**CAREFUL — Irreversible:**
- `careful_duplicates` — Remove duplicate files (~X MB)

Build the question like:
```
question: "What would you like to clean? (check all that apply)"
options: [
  { label: "A - Clear pip cache", description: "~X MB" },
  ...
]
```

After the user selects, map their selections back to the deletion commands below.

### Deletion Hazards

| Issue | Why | Right Way |
|-------|-----|-----------|
| `find <PATH> -exec rm -v {} \;` gets **blocked by Hermes safety timeout** | `find -exec` with `rm` can take several seconds without producing output; Hermes interprets the silence as "user hasn't approved" and blocks | Use explicit `rm -f <path1> <path2>` or `rm -rf <dir>` with direct paths. For bulk operations, use `find ... -delete` (no `-exec` needed). |
| Removing logs while services are writing to them | The service holds an open file handle; disk space isn't freed until the service restarts | Use log truncation (tail -c) instead of delete for active logs. See `references/log-management.md`. |
| Recursive deletion of large directories without counting first | User can't estimate impact; surprises lead to regret | Always `du -sh` before deleting. If >1GB, flag it and ask for confirmation. |
| `find /` for duplicates times out (>120s) | Full-root md5sum scan is too slow on any server with >10K files | Scope duplicates to user-writable paths (`/root`, `/var`, `/opt`, `/home`, `/tmp`). Skip duplicates entirely for full-system scans. |
| Swapfile appears as large file | swapfile (`/swapfile`, `.swap*`) is often >1GB and looks like waste | The Large Files command above excludes them by name. If customizing, add `-not -name "swapfile"`. |
| Active tool venv flagged as "orphaned" | Hermes agent, chatbots, etc. have active venvs named `venv/` | Cross-reference with tools in use before proposing deletion. See venv scan notes above. |

#### Deletion Commands (confirmed items only)

**Linux / WSL:**
```bash
# Clear pip cache
pip cache purge 2>/dev/null || rm -rf ~/.cache/pip/*

# Clear npm cache
npm cache clean --force 2>/dev/null || rm -rf ~/.npm/*

# Clear /tmp
rm -rf /tmp/* 2>/dev/null

# Delete old rotated logs
find <PATH> -name "*.log.*" -type f -delete 2>/dev/null

# Truncate large active logs (keep last 512KB)
for f in $(find <PATH> -name "*.log" -type f 2>/dev/null); do
  size=$(stat -c%s "$f" 2>/dev/null || echo 0)
  if [ "$size" -gt 1048576 ]; then
    tail -c 524288 "$f" > "$f.tmp" && mv "$f.tmp" "$f"
  fi
done

# Delete stale files

# Delete orphaned node_modules

# Delete orphaned venvs

# Delete empty directories
find <PATH> -type d -empty -delete 2>/dev/null
```

---

### Phase 5 — Confirmed Execution

Only after user selects letters:

1. **Echo back** every path to be deleted — no surprises
2. **Final confirmation**: "Ready to proceed? Reply YES to confirm."
3. Execute **one category at a time**, report bytes freed after each
4. Run final disk summary

```
OPERATION COMPLETE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Removed: 47 files, 3 directories
  Space freed: 2.3 GB
  Disk now: 68% used (was 82%)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## Safety Rules (Non-Negotiable)

1. NEVER delete system dirs — `/usr`, `/bin`, `/etc`, `/boot`
2. NEVER delete without confirmation — even if user says "just clean it all"
3. ALWAYS show full paths before deletion
4. Offer dry-run for any bulk deletion over 1 GB
5. If uncertain about a file, mark it REVIEW FIRST and skip it
