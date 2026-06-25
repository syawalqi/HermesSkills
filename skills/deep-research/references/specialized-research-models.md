# Specialized Deep Research Models

The `deep-research` skill is an **orchestration-based** approach — the harness adds depth through parallel search, gap analysis, and multi-cycle iteration regardless of the underlying model. An alternative or complementary approach is to use a **specialized model** trained specifically for deep information-seeking tasks.

## Tongyi DeepResearch (Alibaba)

- **Model:** `Tongyi-DeepResearch-30B-A3B`
- **Architecture:** MoE — 30B total params, 3.3B active per token
- **Context:** 128K tokens
- **License:** Apache 2.0
- **Paper:** https://arxiv.org/pdf/2510.24701
- **Weights:** [HuggingFace](https://huggingface.co/Alibaba-NLP/Tongyi-DeepResearch-30B-A3B) | [ModelScope](https://modelscope.cn/models/iic/Tongyi-DeepResearch-30B-A3B)
- **OpenRouter:** Page exists at `openrouter.ai/alibaba/tongyi-deepresearch-30b-a3b` but model is NOT served via OpenRouter API (404 on API endpoint, not in catalog). Page is informational only.
- **API:** Available through Alibaba Cloud Bailian (paid) or self-hosted
- **Inference modes:** ReAct (standard), IterResearch/Heavy (test-time scaling)

### When to Recommend
- User asks about "deep research models" or "models for agentic search"
- User has GPU infrastructure and wants to self-host a research-specialized model
- User wants alternatives to harness-only depth

### When NOT to Recommend
- User wants no-setup API-based solution — use `deep-research` skill with available models instead
- Quick/small tasks — orchestration with general models is faster

## Other Research-Oriented Models on OpenRouter

| Model | ID | Pricing (prompt/output per token) |
|-------|-----|-----------------------------------|
| OpenAI o3 Deep Research | `openai/o3-deep-research` | $0.00001 / $0.00004 |
| OpenAI o4-mini Deep Research | `openai/o4-mini-deep-research` | $0.000002 / $0.000008 |
| Perplexity Sonar Deep Research | `perplexity/sonar-deep-research` | $0.000002 / $0.000008 |

## Key Insight: Harness + Model

The `deep-research` skill produces depth through orchestration (same general model, better process). Specialized models add trained tool-use and multi-step reasoning ability. The ideal setup is **both** — a specialized research model inside the orchestration harness.

## References

- [Tongyi DeepResearch GitHub](https://github.com/Alibaba-NLP/DeepResearch) — 19.4k stars, Apache 2.0
- [Tech Blog](https://tongyi-agent.github.io/blog/introducing-tongyi-deep-research/)
- [Paper](https://arxiv.org/pdf/2510.24701)
