# Cost Monitoring — Real Token Usage from state.db

Don't guess token costs — query the profile's SQLite `state.db` for real session data.

## Schema

Each profile's `~/.hermes/profiles/<name>/state.db` has a `sessions` table with:

| Column | Type | Description |
|--------|------|-------------|
| `input_tokens` | INTEGER | Fresh input tokens (charged at input rate) |
| `output_tokens` | INTEGER | Generated output tokens (charged at output rate) |
| `cache_read_tokens` | INTEGER | System prompt cache hits (charged at cache rate) |
| `estimated_cost_usd` | REAL | May be null/0 if no pricing was configured |
| `actual_cost_usd` | REAL | Same — provider-side billing not reflected |
| `model` | TEXT | e.g. `deepseek-v4-flash` |
| `billing_base_url` | TEXT | e.g. `https://opencode.ai/zen/go/v1` |

`estimated_cost_usd` and `actual_cost_usd` are often 0 — the pricing info isn't populated by Hermes itself. Always calculate manually from the raw token counts using the provider's per-model rates.

## Query — Cost per profile

```sql
SELECT 
  ROUND(SUM(input_tokens) * 0.14 / 1000000, 2) as input_cost,
  ROUND(SUM(output_tokens) * 0.28 / 1000000, 2) as output_cost,
  ROUND(SUM(cache_read_tokens) * 0.0028 / 1000000, 2) as cache_cost,
  ROUND((SUM(input_tokens) * 0.14 + SUM(output_tokens) * 0.28 + SUM(cache_read_tokens) * 0.0028) / 1000000, 2) as total,
  SUM(input_tokens) as in_tok,
  SUM(output_tokens) as out_tok,
  SUM(cache_read_tokens) as cache_tok
FROM sessions 
WHERE model LIKE '%flash%';
```

Run this on each profile's `state.db` (researcher, writer, reviewer) and sum the totals.

## Query — Session count breakdown

```sql
SELECT COUNT(*) as sessions,
       SUM(input_tokens) as total_input,
       SUM(output_tokens) as total_output,
       SUM(cache_read_tokens) as total_cache_read
FROM sessions 
WHERE model LIKE '%flash%';
```

## DeepSeek V4 Flash rates (OpenCode Go)

| Component | Rate per 1M tokens |
|-----------|-------------------|
| Input (fresh) | $0.14 |
| Output | $0.28 |
| Cache read | $0.0028 |

## Reference: Actual cost from Ch01-Ch28 (Web Development study)

These are the **real** numbers for 28 completed chapters across ~125 total sessions (researcher + subagents + writer + reviewer):

| Profile | Sessions | Input | Output | Cache reads | Cost |
|---------|----------|-------|--------|-------------|------|
| Researcher (+subagents) | 378 | 21.3M | 3.8M | 298M | $4.89 |
| Writer | 38 | 1.1M | 0.39M | 11.6M | $0.30 |
| Reviewer | 54 | 1.3M | 0.27M | 26.6M | $0.34 |
| **Total 28 chapters** | **~470** | **23.8M** | **4.5M** | **336M** | **$5.53** |

### Per-chapter estimate

- **~$0.20 per chapter** (research + write + review)
- Full 41-chapter study: **~$8.10**
- At 98% cache hit rate, most token volume is cached system prompts at $0.0028/1M

### Provider limits context

On OpenCode Go's $10/month plan ($30/week limit):
- 28 chapters consumed ~$5.53 — well within weekly limit
- A full 41-chapter study ($8.10) still fits comfortably
- Provider limit anxiety was overblown — the cache rate makes everything cheap

## Full OpenCode Go Pricing Table (per 1M tokens)

From the official [OpenCode Go docs](https://opencode.ai/docs/go). Prices differ per model — DeepSeek V4 Flash and MiMo-V2.5 are the cheapest by far.

| Model | Input | Output | Cached Read | Cached Write |
|-------|-------|--------|-------------|-------------|
| DeepSeek V4 Flash | $0.14 | $0.28 | $0.0028 | — |
| MiMo-V2.5 | $0.14 | $0.28 | $0.0028 | — |
| MiniMax M3 | $0.30 | $1.20 | $0.06 | — |
| MiniMax M2.7 | $0.30 | $1.20 | $0.06 | $0.375 |
| MiMo-V2.5-Pro | $1.74 | $3.48 | $0.0145 | — |
| DeepSeek V4 Pro | $1.74 | $3.48 | $0.0145 | — |
| Kimi K2.7 Code | $0.95 | $4.00 | $0.19 | — |
| Kimi K2.6 | $0.95 | $4.00 | $0.16 | — |
| GLM-5.2 | $1.40 | $4.40 | $0.26 | — |
| GLM-5.1 | $1.40 | $4.40 | $0.26 | — |
| Qwen3.7 Max | $2.50 | $7.50 | $0.50 | $3.125 |
| Qwen3.7 Plus (≤256K) | $0.40 | $1.60 | $0.04 | $0.50 |
| Qwen3.7 Plus (>256K) | $1.20 | $4.80 | $0.12 | $1.50 |
| Qwen3.6 Plus (≤256K) | $0.50 | $3.00 | $0.05 | $0.625 |
| Qwen3.6 Plus (>256K) | $2.00 | $6.00 | $0.20 | $2.50 |

**Key takeaway:** Flash and MiMo-V2.5 are the same price. Everything else is 3-50× more expensive. If the user asks to "switch models to save money" on OpenCode Go, the answer is: Flash is already the cheapest — only MiMo-V2.5 ties it.

## Request Estimates Per Model

OpenCode Go limits are in **dollar value** ($12/5h, $30/week, $60/month), not request count. The table below estimates requests given each model's typical token-per-request pattern (from observed usage):

| Model | Per 5h | Per week | Per month |
|-------|--------|----------|-----------|
| DeepSeek V4 Flash | ~31,650 | ~79,050 | ~158,150 |
| MiMo-V2.5 | ~30,100 | ~75,200 | ~150,400 |
| MiniMax M3 | ~3,200 | ~8,000 | ~16,000 |
| MiniMax M2.7 | ~3,400 | ~8,500 | ~17,000 |
| MiMo-V2.5-Pro | ~3,250 | ~8,150 | ~16,300 |
| DeepSeek V4 Pro | ~3,450 | ~8,550 | ~17,150 |
| Kimi K2.7 Code | ~1,350 | ~4,630 | ~9,250 |
| Kimi K2.6 | ~1,150 | ~2,880 | ~5,750 |
| GLM-5.2 | ~880 | ~2,150 | ~4,300 |
| GLM-5.1 | ~880 | ~2,150 | ~4,300 |
| Qwen3.7 Max | ~950 | ~2,390 | ~4,770 |
| Qwen3.7 Plus | ~4,300 | ~10,800 | ~21,600 |
| Qwen3.6 Plus | ~3,300 | ~8,200 | ~16,300 |

Average token-per-request patterns from official docs (790 input + 68K cached + 280 output for Flash):
- GLM-5.2/5.1: ~700 in, 52K cached, 150 out
- Kimi K2.7: ~870 in, 55K cached, 200 out
- DeepSeek V4 Pro: ~750 in, 82K cached, 290 out
- DeepSeek V4 Flash: ~790 in, 68K cached, 280 out
- MiMo-V2.5: ~830 in, 71.5K cached, 295 out
- MiniMax M3: ~510 in, 56K cached, 190 out
- Qwen3.7 Max: ~420 in, 66K cached, 200 out

Real-world 28-chapter study: ~$5.53 total across ~470 sessions. At $30/week limit, you'd need to run 3 simultaneous full studies to hit the cap.

## Billing model

OpenCode Go is **token-based pricing with dollar-value limits** — not per-request billing. Each request is priced by actual token usage at the model's per-token rate. The $12/$30/$60 limits are dollar caps, not request caps. Cheaper models (Flash) get vastly more requests than expensive ones (GLM-5.2) within the same dollar limit.

If the limit is hit, requests fall back to free models (slower, rate-limited). If Zen balance credits exist, enable "Use balance" in the console to overflow to paid credits.

## When to use this

- **Before** suggesting a model swap — check real data first. The numbers may prove the current setup is fine.
- **After** completing a study — record actual cost for future reference
- **When** the user questions whether the pipeline is burning their budget — SQLite query gives definitive answer
- **When** deciding which model to use for which role — the price differences between Go models are dramatic (Flash: $0.14/1M input, GLM-5.2: $1.40/1M input = 10×)
