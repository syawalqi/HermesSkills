# Deep Study — Pipeline Setup Requirements

This document captures the infrastructure configuration needed for the deep-study pipeline to work correctly.

## 1. Delegation Config (config.yaml)

```yaml
delegation:
  max_concurrent_children: 10   # batch mode: up to 10 sub-tasks in parallel
  max_async_children: 5         # background mode: at least 5 for 4-5 sub-topics
  max_spawn_depth: 1            # leaf agents cannot delegate further
  subagent_auto_approve: true   # no approval prompts mid-pipeline
```

`max_concurrent_children` controls the synchronous `delegate_task(tasks=[...])` batch mode — the researcher uses this for 3-5 sub-topics. `max_async_children` is the per-subagent limit if background mode is used; bump to 5 so 4-5 sub-topics fit in one batch.

## 2. Kanban Config (config.yaml)

```yaml
kanban:
  dispatch_in_gateway: true           # dispatcher runs in the gateway
  dispatch_interval_seconds: 60       # how often to check for ready cards
  orchestrator_profile: initiator     # orchestrator profile reference
  default_assignee: initiator
  failure_limit: 2                    # max retries before auto-block
```

The dispatcher runs inside the gateway process. Cards are checked every 60 seconds for spawnable ready tasks.

## 3. Profile Requirements

Four agent profiles with these directory names (exact match):

| Profile dir       | Model              | Toolsets                           |
|-------------------|--------------------|------------------------------------|
| `researcher`      | `deepseek-v4-flash`| terminal, file, web, browser, delegation |
| `writer`          | `deepseek-v4-flash`| terminal, file                     |
| `reviewer`        | `deepseek-v4-flash`| terminal, file, web                |
| `initiator`       | `deepseek-v4-pro`  | terminal, file                     |

Each profile needs:
- `profile.yaml` with description (auto-generated `description_auto: false` is fine)
- `config.yaml` with model/provider/base_url and allowed toolsets
- `.env` with the API key (inherits from the main account if absent)

**Critical:** Profile directory names MUST be `researcher`/`writer`/`reviewer`/`initiator`. The runner script v4.1.0+ maps card assignees to these names correctly. Older runners used `research`/`write`/`review` which caused skipped spawns.

**Delegation config — MUST be in the RESEARCHER profile config, not just global:**
Profile-level configs are NOT merged with the global config.yaml. The `_get_max_concurrent_children()` function reads only the active profile's config, so the global delegation settings are invisible to worker sessions.
```yaml
# ~/.hermes/profiles/researcher/config.yaml
delegation:
  max_concurrent_children: 10   # batch mode: up to 10 sub-topics in parallel
  max_async_children: 5         # background mode: at least 5
```
Without this, the researcher falls back to the hardcoded default of 3 and can only research 3 sub-topics per batch.

## 4. Runner Script

Located at: `scripts/deep-study-runner.py`

Key behaviors (v4.1.0+):
- Creates cards with `workspace_kind='dir'` and shared workspace path (not per-card `scratch`)
- Assigns cards to correct profile names: `researcher`, `writer`, `reviewer`
- Card bodies include absolute paths (e.g. `/root/research-study/{Topic}/findings_ch01.md`)
- Uses `workspace` parameter for all card INSERTs (including Upload + Cleanup)
- Idempotent — safe to re-run on existing board (INSERT OR IGNORE)

## 5. Workspace Convention

All study artifacts live under:
```
/root/research-study/{Topic-Slug}/
```

This is set as the shared workspace for ALL cards via `workspace_kind='dir'` + `workspace_path`. This avoids per-card scratch folders (~125 for a 41-chapter study) and ensures the writer can find the researcher's findings file.

### Folder Structure (v4.5.0+)

Each study workspace uses three subdirectories:

```
/root/research-study/{Topic-Slug}/
├── research/ch{N}/     ← Subagents write raw sub-topic findings here (one file per sub-topic)
├── findings/            ← Researcher consolidates into findings_ch{N}.md here
├── chapters/            ← Writer writes chapter files here
├── bonus/               ← Extra/bonus research files (no chapter number)
├── study-state.json
└── chapters.json
```

**Who writes where:**

| Role | Writes to | Reads from |
|------|-----------|------------|
| Subagent (via delegate_task) | `research/ch{N}/sub_{i}.md` | — |
| Researcher (consolidator) | `findings/findings_ch{N}.md` | `research/ch{N}/` (all sub-files) |
| Writer | `chapters/ch{N}-topic-slug.md` | `findings/findings_ch{N}.md`, optionally `research/ch{N}/` |
| Reviewer | — | `findings/`, `research/ch{N}/`, `chapters/` |

### Mid-Study Migration

If changing the folder structure while a study is already running:

1. Create the directories: `mkdir -p findings chapters research/ch{N}/ bonus`
2. Move existing files to their new locations (findings_ch{N}.md → findings/, ch*.md → chapters/, sub-files → research/ch{N}/)
3. Update card bodies for all remaining todo cards via SQLite:
   ```sql
   UPDATE tasks SET body = REPLACE(body,
     '`/path/findings_ch{N}.md`',
     '`/path/findings/findings_ch{N}.md`')
   WHERE status IN ('todo','ready');
   ```
4. Update the Upload card's rclone command to use the new include patterns
5. Running cards (already mid-execution) still use old paths — move their output files after they complete

## 6. Watchdog Env Var Pattern

The `kanban-watchdog.py` script uses a two-tier board detection strategy:

1. **Fast path** — checks `KANBAN_BOARD_SLUG` env var (set by shell wrapper)
2. **Slow path** — parses `hermes kanban boards list` CLI output for the `●`-marked active board

The shell wrapper (`study-<slug>-watchdog.sh`) sets the env var before calling Python:

```bash
export KANBAN_BOARD_SLUG='<slug>'
exec python3 '...kanban-watchdog.py'
```

This avoids the 10-15s CLI call. The runner script that generates the wrapper MUST include this env var line. Without it, the Python script falls back to the slow CLI path (may timeout in edge cases).

### Stdout Redirection

The shell wrapper's `hermes kanban boards switch` command leaks its success message on stdout.
With `no_agent: true` cron jobs, stdout IS the delivered message — so the switch message drowns out the watchdog output.

**Always redirect both streams:** `>/dev/null 2>&1` instead of just `2>/dev/null`.

## 7. Card Body Instructions

Research card bodies now explicitly instruct:
```
⚠ Use delegate_task(tasks=[...]) batch mode — do NOT use background=True per sub-topic.
```

This prevents the `max_async_children: 3` limit from blocking 4+ sub-topic batches.
