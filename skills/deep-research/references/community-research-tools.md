# Community Research Tools for Hermes

Discovered June 4 2026 — survey of the Hermes ecosystem for research beyond the built-in deep-research skill.

## omh-deep-research (witt3rd/oh-my-hermes)

Multi-phase deep research skill: decompose → parallel search → synthesize → verify citations. Part of a larger multi-agent pipeline (interview → plan → execute).

**Install status: ✅ INSTALLED (Jun 11 2026)** — full OMH suite (10 skills + plugin) installed locally at `~/.hermes/skills/omh-*/`.

Available as slash commands: `/omh-deep-research`, `/omh-autopilot`, `/omh-deep-interview`, `/omh-ralplan`, `/omh-ralph`, `/omh-ralph-driver`, `/omh-ralph-task`, `/omh-ralplan-driver`, `/omh-triage`, `/omh-triage-driver`.

Install (standard):
```bash
hermes skills tap add witt3rd/oh-my-hermes
hermes skills install omh-deep-research   # or any single skill
```

Install all skills:
```bash
hermes skills tap add witt3rd/oh-my-hermes
hermes skills install omh-deep-research
hermes skills install omh-ralplan omh-ralph omh-ralph-driver omh-ralph-task omh-ralplan-driver omh-deep-interview omh-autopilot omh-triage omh-triage-driver
```

⚠️ **Symlink workaround** — If `~/.hermes` is a symlink (e.g., hermes-config setup), `hermes skills install` may fail with "not in subpath of /root/.hermes/skills". Fix: clone repo and copy skills manually:
```bash
git clone --depth 1 https://github.com/witt3rd/oh-my-hermes.git /tmp/oh-my-hermes
cp -r /tmp/oh-my-hermes/plugins/omh/skills/* ~/.hermes/skills/
# Optional: copy plugin
cp -r /tmp/oh-my-hermes/plugins/omh ~/.hermes/plugins/omh
hermes plugins enable omh
rm -rf /tmp/oh-my-hermes
```

## evey-research (42-evey/hermes-plugins)

Plugin providing web_research, web_extract, save_finding tools. Uses SearXNG + Crawl4AI.

Install:
```bash
git clone https://github.com/42-evey/hermes-plugins.git
cp -r hermes-plugins/evey-* ~/.hermes/plugins/
```

## kanban swarm (built-in Hermes)

Multi-agent orchestration via CLI. Durable persistence for background research.
```bash
hermes kanban swarm "goal" --worker researcher:"title" --verifier reviewer --synthesizer writer
```

## web-search-plus (robbyczgw-cla) ⭐209

Multi-provider search routing (Serper, Tavily, Exa, Linkup, Firecrawl).
```bash
hermes plugins install robbyczgw-cla/hermes-web-search-plus --enable
```

## Tongyi DeepResearch (Alibaba NLP) ⭐19.4k

**Not a harness — it's a model.** Tongyi-DeepResearch-30B-A3B is a 30B-parameter MoE language model (3.3B active per token) purpose-trained for deep research / long-horizon information seeking tasks. Released by Alibaba's Tongyi Lab under Apache 2.0.

**Key facts:**
- 128K context window, 30B total / 3.3B active (MoE)
- Trained on synthetic agentic interaction data (pre-training + SFT + RL via GRPO)
- ReAct (lightweight) and IterResearch (heavy/test-time scaling) inference modes
- SOTA at release on: Humanity's Last Exam, BrowseComp, WebWalkerQA, GAIA, FRAMES
- Available on HuggingFace, ModelScope, and claimed on OpenRouter (`alibaba/tongyi-deepresearch-30b-a3b`) — but not found in OpenRouter API list (337 models, checked Jun 2026)

**Why it matters for the deep-research skill:**
Tongyi DeepResearch is a specialized deep-research *model* — it performs better at research tasks than general-purpose LLMs. You'd pair it with a harness (like this deep-research skill or omh-deep-research) for maximum effect. The model handles the reasoning; the harness handles the orchestration (parallel search, gap analysis, counter-search). Don't confuse it with a harness itself.

**Links:**
- GitHub: [Alibaba-NLP/DeepResearch](https://github.com/Alibaba-NLP/DeepResearch)
- Paper: [arxiv.org/pdf/2510.24701](https://arxiv.org/pdf/2510.24701)
- HF: [Alibaba-NLP/Tongyi-DeepResearch-30B-A3B](https://huggingface.co/Alibaba-NLP/Tongyi-DeepResearch-30B-A3B)

---

## When to use which

Quick one-off research → deep-research skill (manual workflow)
Automated pipeline called repeatedly → omh-deep-research
Full research-to-delivery pipeline → omh-autopilot
Background persistent research → kanban swarm
Better search quality → web-search-plus plugin
Plugin-based tools → evey-research plugin

## Key insight

Deep research is a harness orchestration problem, not a model capability. Same model produces shallow vs deep output depending on whether it runs with parallel sub-agents + gap analysis cycles vs single-pass search. No new model needed.
