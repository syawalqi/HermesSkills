# Holographic Memory Setup & Troubleshooting

## Config Section (Optional)

The `plugins.hermes-memory-store` section in config.yaml is **optional** — the plugin works with built-in defaults. But the dreaming skill's Phase 0 checks for it. Adding it prevents false alarms.

```yaml
plugins:
  hermes-memory-store:
    db_path: $HERMES_HOME/memory_store.db
    auto_extract: true          # Auto-mine conversations for facts
    default_trust: 0.5
    min_trust_threshold: 0.3
    temporal_decay_half_life: 90  # days, 0 = disabled
    hrr_dim: 1024
```

## Rebuilding HRR Vectors

If facts exist but `hrr_vector` is NULL (e.g., added before numpy was installed):

```python
import sys
sys.path.insert(0, '/usr/local/lib/hermes-agent')
from plugins.memory.holographic.store import MemoryStore

store = MemoryStore(db_path='/root/.hermes/memory_store.db', default_trust=0.5, hrr_dim=1024)
count = store.rebuild_all_vectors(dim=1024)
print(f'Rebuilt {count} facts')
store.close()
```

## Populating from MEMORY.md

```python
from plugins.memory.holographic.store import MemoryStore

store = MemoryStore(db_path='/root/.hermes/memory_store.db')

# Dedup via direct content check (FTS5 chokes on special chars)
conn = store._conn
existing = {row[0][:80].lower() for row in conn.execute('SELECT content FROM facts').fetchall()}

facts = [
    ('fact content here', 'category', 'tag1,tag2'),
    # category: user_pref, project, tool, general
]
for content, category, tags in facts:
    if content[:80].lower() not in existing:
        store.add_fact(content, category=category, tags=tags)
```

**FTS5 pitfall:** Don't use `search_facts()` for dedup — FTS5 MATCH fails on special chars (quotes, slashes, dots). Use direct SQL `SELECT content FROM facts` instead.

## Auto-Mirror from MEMORY.md

The `on_memory_write` hook in the holographic plugin automatically mirrors `memory(action='add')` calls to holographic facts. This means:
- Facts added via `memory()` tool → also appear in holographic
- But mirrored facts may not have HRR vectors (hook calls `add_fact` but vectors depend on entity extraction)

If mirrored facts lack vectors, run `rebuild_all_vectors()`.

## Verifying Health

```python
import sqlite3
conn = sqlite3.connect('/root/.hermes/memory_store.db')
total = conn.execute('SELECT COUNT(*) FROM facts').fetchone()[0]
hrr = conn.execute('SELECT COUNT(*) FROM facts WHERE hrr_vector IS NOT NULL').fetchone()[0]
entities = conn.execute('SELECT COUNT(*) FROM entities').fetchone()[0]
banks = conn.execute('SELECT COUNT(*) FROM memory_banks').fetchone()[0]
print(f'Facts: {total}, HRR: {hrr}/{total}, Entities: {entities}, Banks: {banks}')
```
