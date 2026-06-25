# Session Cleanup (Deep Study Pre-Flight)

## Why

Deep study pipelines spawn 200+ subagent sessions that accumulate in `~/.hermes/state.db` (the main profile's session store). These sessions bloat the DB to >100MB and slow down FTS queries.

## Detecting Bloat

```bash
# Total session count by source
python3 -c "
import sqlite3
c = sqlite3.connect('$HOME/.hermes/state.db')
for r in c.execute('SELECT source, COUNT(*) FROM sessions GROUP BY source'):
    print(f'{r[0]}: {r[1]}')
c.close()
"

# Storage used
du -sh ~/.hermes/state.db

# Profile state DBs
du -sh ~/.hermes/profiles/*/state.db
```

A healthy state.db is ~10-30MB. If you see 200+ subagent sessions and 100MB+, prune.

## The Problem with `hermes sessions prune`

```bash
hermes sessions prune --source subagent --older-than 1 -y
```

This command uses `ended_at` timestamps, not `started_at`. Most subagent sessions never get an `ended_at` (they're left open when the parent session ends). So the CLI often prunes **0 sessions** even when there are 200+ old ones.

## Workaround: Direct SQL Deletion

### 1. Delete Sessions + Messages

```python
import sqlite3, time, os

db = os.path.expanduser('~/.hermes/state.db')
conn = sqlite3.connect(db)
now = time.time()
one_day = now - 86400

# Identify old subagent sessions using started_at
deletable = conn.execute(
    'SELECT id FROM sessions WHERE source = ? AND started_at < ?',
    ('subagent', one_day)
).fetchall()
ids = [r[0] for r in deletable]

if ids:
    ph = ','.join(['?'] * len(ids))
    mc = conn.execute(f'SELECT COUNT(*) FROM messages WHERE session_id IN ({ph})', ids).fetchone()[0]
    conn.execute(f'DELETE FROM messages WHERE session_id IN ({ph})', ids)
    conn.execute(f'DELETE FROM sessions WHERE id IN ({ph})', ids)
    conn.commit()
    print(f'Deleted {len(ids)} sessions, {mc} messages')
```

### 2. Rebuild FTS Indexes

The `messages_fts` and `messages_fts_trigram` tables hold copies of deleted content. Rebuild them:

```python
conn.execute("INSERT INTO messages_fts(messages_fts) VALUES('rebuild')")
conn.execute("INSERT INTO messages_fts_trigram(messages_fts_trigram) VALUES('rebuild')")
conn.commit()
```

### 3. VACUUM to Reclaim Space

```python
conn.execute("VACUUM")
conn.close()
```

## Profile DBs Too

Each profile (`researcher`, `writer`, `reviewer`, `initiator`) has its own `state.db` at `~/.hermes/profiles/<name>/state.db`. Apply the same pattern if their sessions are old.

## Sanity Check After Cleanup

```bash
python3 -c "
import sqlite3, os
c = sqlite3.connect(os.path.expanduser('~/.hermes/state.db'))
r = c.execute('SELECT source, COUNT(*) FROM sessions GROUP BY source').fetchall()
print(f'Remaining: {sum(x[1] for x in r)} sessions')
for s, cnt in r: print(f'  {s}: {cnt}')
c.close()
"
du -sh ~/.hermes/state.db
```

## When to Skip

- If the DB has < 30 subagent sessions and is < 50MB, there's no need to prune.
- If you're mid-study, don't prune running sessions — only prune sessions older than 24h.
