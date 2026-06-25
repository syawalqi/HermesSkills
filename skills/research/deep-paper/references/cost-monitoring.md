# Deep Paper: Cost Monitoring

## Pricing Reference (OpenCode Go)

All models use DeepSeek V4 Flash on opencode-go by default. DeepSeek V4 Flash and MiMo-V2.5 are the cheapest models on the platform — everything else is 3-50× more expensive.

### DeepSeek V4 Flash rates

| Component | Rate per 1M tokens |
|-----------|-------------------|
| Input (fresh) | $0.14 |
| Output | $0.28 |
| Cached read | **$0.0028** |

### Plan limits (dollar-value caps, not request counts)

| Window | Limit |
|--------|-------|
| Per 5 hours | $12 |
| Per week | $30 |
| Per month | $60 |

### Full OpenCode Go pricing table (per 1M tokens)

| Model | Input | Output | Cached Read |
|-------|-------|--------|-------------|
| **DeepSeek V4 Flash** | **$0.14** | **$0.28** | **$0.0028** |
| MiMo-V2.5 | $0.14 | $0.28 | $0.0028 |
| MiniMax M3 | $0.30 | $1.20 | $0.06 |
| MiMo-V2.5-Pro | $1.74 | $3.48 | $0.0145 |
| DeepSeek V4 Pro | $1.74 | $3.48 | $0.0145 |
| Kimi K2.7 Code | $0.95 | $4.00 | $0.19 |
| Kimi K2.6 | $0.95 | $4.00 | $0.16 |
| GLM-5.2 | $1.40 | $4.40 | $0.26 |
| GLM-5.1 | $1.40 | $4.40 | $0.26 |
| Qwen3.7 Max | $2.50 | $7.50 | $0.50 |

**Key takeaway:** Flash is already the cheapest. Never suggest switching to another Go model for cost savings — none are cheaper.

### Request estimates per model (within dollar limits)

Based on typical token-per-request patterns from official docs. Flash dominates because its token rates are lowest:

| Model | Per 5h | Per week | Per month |
|-------|--------|----------|-----------|
| DeepSeek V4 Flash | ~31,650 | ~79,050 | ~158,150 |
| MiMo-V2.5 | ~30,100 | ~75,200 | ~150,400 |
| MiniMax M3 | ~3,200 | ~8,000 | ~16,000 |
| DeepSeek V4 Pro | ~3,450 | ~8,550 | ~17,150 |
| GLM-5.2 | ~880 | ~2,150 | ~4,300 |

DeepSeek V4 Flash average request pattern: ~790 input, 68K cached, 280 output tokens.

### Billing model

OpenCode Go uses **token-based pricing with dollar-value limits** — NOT per-request billing. Each request costs based on its actual token count at the model's per-token rate. The $12/$30/$60 limits are dollar caps, not request caps. Cheaper models get vastly more requests within the same dollar limit.

If the limit is hit, requests fall back to free models. If Zen balance credits exist, enable "Use balance" to overflow to paid credits instead.

## Estimated Cost Per Paper

Based on deep-study metrics (~$0.20/chapter for 28 chapters = $5.53 total):

| Component | Est. cost |
|-----------|-----------|
| Phase 1: Lit Review (researcher + delegation) | ~$1.50 |
| Phase 2: 5 sections × research | ~$2.50 |
| Phase 2: 5 sections × write + review | ~$1.00 |
| Phase 3: Compiler | ~$0.30 |
| **Total per paper (est.)** | **~$5.30** |

At 98% cache hit rate, most token volume is cached system prompts at $0.0028/1M. Real costs are likely lower than estimates.

## Real Cost Verification

Don't guess — query the profile's SQLite `state.db` for real session data:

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

## Reference: Actual cost from Web Development study (28 chapters)

| Profile | Sessions | Input | Output | Cache reads | Cost |
|---------|----------|-------|--------|-------------|------|
| Researcher (+subagents) | 378 | 21.3M | 3.8M | 298M | $4.89 |
| Writer | 38 | 1.1M | 0.39M | 11.6M | $0.30 |
| Reviewer | 54 | 1.3M | 0.27M | 26.6M | $0.34 |
| **Total** | **~470** | **23.8M** | **4.5M** | **336M** | **$5.53** |

**Per chapter:** ~$0.20 | **Full 41-chapter extrapolation:** ~$8.10

## Token Efficiency Note

BPE tokenizers (DeepSeek, GPT, Llama, Mistral all use this architecture) tokenize scripts differently:

| Language | Tokens/char (typical) | Example |
|----------|----------------------|---------|
| English | ~0.15-0.25 | "artificial intelligence" (22 chars → ~5 tokens) |
| Chinese | ~0.80-1.20 | "人工智能" (4 chars → ~4 tokens) |
| Code | ~0.20-0.30 | "function processData() {" (22 chars → ~6 tokens) |

**Key insight:** English is MORE token-efficient than Chinese for BPE tokenizers, not less. Common English subwords are in the vocabulary (e.g., "application" → ["app", "lication"] = 2 tokens), while each Chinese character is typically 1 separate token. Using Chinese in prompts does NOT reduce token cost — it increases it.

This matters for paper cost estimation when the paper or its sources are bilingual. The ~99% of token volume in a deep-paper run is English-language tool output and content generation, so the effect is negligible in practice.
