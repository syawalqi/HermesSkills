# Holographic Memory Backend Reference

Reference for the Holographic memory provider tools, schema, and configuration.
Used by `agent-dreaming-agnostic` Phase 2 routing.

## Tools

### `fact_store` — Primary fact storage and retrieval

9 actions, one tool:

| Action | Purpose | Required params | Returns |
|--------|---------|----------------|---------|
| `add` | Store a new fact | `content`, `entities` | `{fact_id, trust}` |
| `search` | Keyword lookup | `query` | Matching facts with scores |
| `probe` | All facts about an entity | `entity` | Entity's fact bundle |
| `related` | What connects to an entity | `entity` | Structural adjacency |
| `reason` | Compositional: facts connecting MULTIPLE entities | `entities` | Intersection results |
| `contradict` | Find conflicting facts | `query` or `entities` | Contradiction pairs |
| `update` | Modify a fact | `fact_id`, `content` | Updated fact |
| `remove` | Delete a fact | `fact_id` | Confirmation |
| `list` | List all facts | none | Full fact list |

Optional params: `category` (user_pref/project/tool/general), `tags` (comma-separated), `min_trust` (filter threshold, default 0.3), `limit` (max results, default 10).

### `fact_feedback` — Trust score training

| Action | Purpose | Required params | Effect |
|--------|---------|----------------|--------|
| `helpful` | Mark fact as accurate | `fact_id` | Increases trust score |
| `unhelpful` | Mark fact as outdated/wrong | `fact_id` | Decreases trust score |

Facts below `min_trust_threshold` are filtered from retrieval but remain in storage.
Trust scores range from 0.0 (untrusted) to 1.0 (fully trusted).

## Configuration

In `$HERMES_HOME/config.yaml` — the `plugins.hermes-memory-store` section is
**optional**. The plugin works with built-in defaults if omitted:

```yaml
memory:
  provider: holographic

plugins:
  hermes-memory-store:
    db_path: $HERMES_HOME/memory_store.db   # SQLite path
    auto_extract: false                      # Auto-extract facts from conversations
    default_trust: 0.5                       # Trust score for new facts (0.0–1.0)
    min_trust_threshold: 0.3                 # Minimum trust for retrieval
    temporal_decay_half_life: 0              # Time-based decay in days (0 = disabled)
    hrr_dim: 1024                            # HRR vector dimensionality
```

## HRR (Holographic Reduced Representations)

Holographic memory uses complex-valued vectors and HRR algebra:

- **Encoding:** Words → complex unit vectors (random phase angles)
- **Binding:** Circular convolution — pairs key-value associations
- **Bundling:** Vector addition — superposes multiple bindings
- **Unbinding:** Circular correlation with key → approximate value recovery
- **Similarity:** Cosine similarity between vectors

Key properties:
- **Compositional:** `reason(action='reason', entities=['user', 'project'])` finds
  facts that relate to BOTH entities, not just either one.
- **Sub-millisecond retrieval:** HRR algebra is O(n) with n = stored facts.
- **Noisy recall:** As stored facts increase, SNR decreases. The trust scoring
  system is designed to counteract this by decaying low-quality facts.

## Entity Strategy

Entities are the backbone of holographic retrieval. Every fact should be
associated with at least one entity:

| Fact type | Entity | Example |
|-----------|--------|---------|
| User preference | `user` | "Prefers concise responses" |
| Project fact | project name | "Ghostfolio runs on port 3333" |
| Tool quirk | tool name | "Docker needs --network=host for Tailscale" |
| Environment | `environment` | "Server runs Ubuntu 22.04" |
| Cross-cutting | Multiple | `['user', 'openroom']` for "Josh is the maintainer of OpenRoom" |

**Rule of thumb:** If you'd want to recall this fact when probing an entity, that
entity should be in the fact's entity list.

## Pitfalls

### FTS5 special characters break `search`
The `search` action uses SQLite FTS5 `MATCH`, which interprets punctuation as
query operators. Queries containing quotes, slashes, dots, parentheses, or
`=` will throw `fts5: syntax error` or `no such column` errors.

**Workaround:** When checking for duplicates before `add`, use direct SQL
(`SELECT content FROM facts WHERE content LIKE ?`) instead of
`fact_store(action='search')`. For user-facing searches, keep queries to
alphanumeric words only.

### HRR vectors require numpy
HRR encoding (`_compute_hrr_vector`) is a no-op when numpy is not installed
(`_hrr_available = False`). Facts added without numpy will have
`hrr_vector = NULL` — they work for FTS5 keyword search but not for
`probe`, `reason`, or `related` (which fall back to keyword search).

**Fix:** After installing numpy, rebuild all vectors:
```python
from plugins.memory.holographic.store import MemoryStore
store = MemoryStore(db_path='~/.hermes/memory_store.db')
store.rebuild_all_vectors()
```

### `on_memory_write` mirror may produce vectorless facts
When the built-in `memory()` tool writes to MEMORY.md, the
`on_memory_write` hook mirrors the entry as a holographic fact. This
calls `store.add_fact()` directly, which DOES compute HRR vectors (numpy
permitting). However, if the mirror runs in a context where numpy import
fails silently, the fact will lack a vector. Verify with
`fact_store(action='list')` after writes.

## Comparison with Built-in MEMORY.md

| Feature | Built-in (MEMORY.md) | Holographic |
|---------|---------------------|-------------|
| Storage | Flat markdown file | SQLite database |
| Capacity | 2,200 chars hard limit | Unlimited (practical: thousands of facts) |
| Retrieval | Injected into system prompt (always visible) | On-demand via tool calls |
| Compositional queries | No (grep at best) | Yes (HRR reason/probe/related) |
| Trust/decay | Manual (remove stale entries) | Automatic (trust scoring + feedback) |
| Entry format | Free text, § delimited | Structured: content + category + entities + tags |
| Bloat handling | Phase 2.5 Condensation (built into dreaming) | `fact_feedback(action='unhelpful')` decay |
| Offline/air-gapped | Yes (local file) | Yes (local SQLite) |
| Multi-profile safe | Via `$HERMES_HOME` | Via `$HERMES_HOME` |
