# Holographic Memory Setup — Detailed Reference

## Complete Setup Procedure

### Step 1: Verify prerequisites
```bash
# Check numpy
python3 -c "import numpy; print('numpy:', numpy.__version__)"

# Check current memory status
hermes memory status
```

### Step 2: Configure provider
```bash
hermes config set memory.provider holographic
```

### Step 3: Add plugin config (recommended)
Edit `~/.hermes/config.yaml` and add under `plugins:`:
```yaml
plugins:
  hermes-memory-store:
    db_path: $HERMES_HOME/memory_store.db
    auto_extract: true
    default_trust: 0.5
    min_trust_threshold: 0.3
    temporal_decay_half_life: 90
    hrr_dim: 1024
```

**Note:** The `plugins.hermes-memory-store` section is OPTIONAL. The plugin has built-in defaults and works without it. Adding it allows tuning and enables `auto_extract`.

### Step 4: Restart gateway
```bash
hermes gateway restart
```

### Step 5: Verify
```bash
hermes memory status
# Should show:
#   Provider:  holographic
#   Plugin:    installed ✓
#   Status:    available ✓
```

## Rebuilding HRR Vectors

If facts exist but HRR vectors are NULL (e.g., facts added before numpy was installed):

```python
import sys
sys.path.insert(0, '/usr/local/lib/hermes-agent')
from plugins.memory.holographic.store import MemoryStore

store = MemoryStore(
    db_path='/root/.hermes/memory_store.db',
    default_trust=0.5,
    hrr_dim=1024
)
count = store.rebuild_all_vectors(dim=1024)
print(f'Rebuilt HRR vectors for {count} facts')

# Verify
import sqlite3
conn = sqlite3.connect('/root/.hermes/memory_store.db')
hrr = conn.execute('SELECT COUNT(*) FROM facts WHERE hrr_vector IS NOT NULL').fetchone()[0]
total = conn.execute('SELECT COUNT(*) FROM facts').fetchone()[0]
print(f'HRR vectors: {hrr}/{total}')
conn.close()
store.close()
```

## Checking Holographic Health

```python
import sqlite3
conn = sqlite3.connect('/root/.hermes/memory_store.db')

# Fact count
total = conn.execute('SELECT COUNT(*) FROM facts').fetchone()[0]

# HRR vector coverage
hrr = conn.execute('SELECT COUNT(*) FROM facts WHERE hrr_vector IS NOT NULL').fetchone()[0]

# Entity count
entities = conn.execute('SELECT COUNT(*) FROM entities').fetchone()[0]

# Memory banks
banks = conn.execute('SELECT bank_name, fact_count FROM memory_banks').fetchall()

# Trust distribution
avg_trust = conn.execute('SELECT AVG(trust_score) FROM facts').fetchone()[0]
below_threshold = conn.execute('SELECT COUNT(*) FROM facts WHERE trust_score < 0.3').fetchone()[0]

print(f'Facts: {total}, HRR: {hrr}/{total}, Entities: {entities}')
print(f'Avg trust: {avg_trust:.2f}, Below threshold: {below_threshold}')
print(f'Banks: {len(banks)}')
for b in banks:
    print(f'  {b[0]}: {b[1]} facts')

conn.close()
```

## Dreaming Skill Interaction

The `agent-dreaming-agnostic` skill auto-detects the holographic backend via:
1. Checking `memory.provider` in config.yaml
2. Checking for `plugins.hermes-memory-store` section (non-blocking if missing)
3. Verifying `fact_store` tool availability in toolset

**Known issues:**
- Before patching (2026-06-16), the dreaming skill would false-alarm "plugin missing"
  when the `plugins.hermes-memory-store` section was absent. Patched to treat this
  as non-blocking.
- Cron jobs have `skip_memory=True` hardcoded in Hermes core (`cron/scheduler.py:1686`),
  which blocks `fact_store` access during scheduled runs. Patched (2026-06-17) to add
  SQLite fallback: cron can now **read** fact_store via direct DB query for analysis
  and REM recommendations, but cannot **write** (prune/update/merge). Manual runs
  (`hermes cron run <id>`) have full access.

## HRR Algebra Operations

With numpy installed and vectors computed:
- `fact_store(action='search', query='...')` — FTS5 + Jaccard + HRR hybrid search
- `fact_store(action='probe', entity='...')` — HRR algebraic entity recall
- `fact_store(action='related', entity='...')` — Structural adjacency
- `fact_store(action='reason', entities=['A', 'B'])` — Compositional multi-entity query
- `fact_store(action='contradict')` — Find conflicting facts

Without numpy: only `search` works (FTS5 keyword matching). `probe`, `related`, `reason`, `contradict` fall back to keyword search or return empty.

## Common Issues

### "Holographic configured but plugin not wired"
- **Cause:** `plugins.hermes-memory-store` section missing from config.yaml
- **Fix:** Add the section (see Step 3 above), OR ignore — plugin works with defaults
- **Impact:** Dreaming skill false-alarms but functionality is unaffected

### Facts have no HRR vectors
- **Cause:** numpy was not installed when facts were added
- **Fix:** Run `rebuild_all_vectors()` (see Rebuilding section above)
- **Impact:** `probe`, `related`, `reason`, `contradict` won't work properly

### FTS5 syntax errors on search
- **Cause:** Query contains special characters (quotes, slashes, dots)
- **Fix:** Use simple keyword queries, avoid special characters
- **Impact:** `search` fails, but `probe`/`related` via HRR still work
