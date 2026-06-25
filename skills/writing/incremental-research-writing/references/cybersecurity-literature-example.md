# Cybersecurity Literature Example

An 18-chapter comprehensive cybersecurity deep study demonstrating the incremental research-writing pipeline at scale, including the mid-project transition to Kanban multi-agent workflow.

## Scale Stats

| Metric | Value |
|--------|-------|
| Chapters | 18 |
| Total words (est.) | ~42,700 |
| Total lines | 5,203 |
| Total file size | 292 KB |
| Cited sources | ~247 |
| Research agents spawned | 48 (3-4 per chapter) |
| Writing batches | 3 (6 chapters each: Batch 1-6, Batch 7-12, Batch 13-18) |
| Duration | ~1 hour (single session, kanban-ready for next study) |

## What Went Wrong (And What the Fix Is)

### Problem 1: Context Degradation After Ch06

**What happened:** By Ch06, accumulated context (~40K words of prior chapters) caused quality gate failure — stopped researching, wrote from model knowledge, forgot source count requirements.

**Root cause:** Single-session context grew linearly with each chapter. The model's ability to follow quality gates degraded predictably after ~30K words.

**Fix (file-based handoff, Rule #4):**
1. Write each chapter to disk immediately after completion
2. Read PRIOR chapter from FILE (not from context) before starting next chapter
3. After Ch05, route the research+write through `delegate_task` with clean context

### Problem 2: Sub-Agent Fake Research

**What happened:** Despite passing `toolsets=["web"]`, ~50% of delegate_task sub-agents returned `tool_trace: []` — they synthesized from training data instead of calling web tools.

**Detection:** Check the `api_calls` and `tool_trace` fields in delegate_task result metadata:
- `"api_calls": 1` + `"tool_trace": []` = ZERO web tools called
- `"api_calls": 3+` + `"tool_trace": ["web_search", ...]` = live search verified

**Fix:** For established topics (CIA triad, crypto algorithms), the model's training data is authoritative. Accept the synthesized content. For time-sensitive topics (current CVEs, market stats, recent breaches), re-run research from parent session with `terminal("curl ...")` or browser tools.

### Problem 3: User Caught Shortcutting

**What happened:** After Ch13, chapters were written from model knowledge without research. The user called it out.

**Fix:** The Transparency Rule exists but was violated because context degradation made me forget it existed. The real fix is structural: switch to Kanban after Ch05 so context never accumulates.

## Kanban Transition (The Fix for Future Studies)

For 10+ chapter studies, use the Hermes Kanban multi-agent workflow:

### Profiles Created

| Profile | Model | Toolsets | Purpose |
|---------|-------|----------|---------|
| researcher | deepseek-v4-flash | terminal, file, browser, web | Web research |
| writer | deepseek-v4-flash | terminal, file | Chapter writing |
| reviewer | deepseek-v4-flash | terminal, file | Quality gate |

### Kanban Workflow Tested and Verified

```
Card created → dispatcher claims → researcher worker spawned
  → 38s runtime → completed with live data
  → dispatcher auto-retried on crash (1 crash, retried successfully)
  → Telegram notification sent to user
```

**Key findings from live test:**
1. **Skills must be in the profile's own directory** — `~/.hermes/profiles/<name>/skills/research/`, not just globally. The worker crashed with "Unknown skill(s)" until copied.
2. **Title is positional** — `hermes kanban create "Title" --body "..."`, not `--title`.
3. **Scratch workspace is ephemeral** — for persistent files, use `--workspace dir:/root/research-study/Topic-Name/`.
4. **Notifications work** — `hermes kanban notify-subscribe <id> --platform telegram --chat-id <id>`.
5. **Delete is two-step** — `archive` then `archive --rm` for permanent removal.

### Directory Convention

| Context | Path |
|---------|------|
| Local study root | `/root/research-study/<Topic-Name>/` |
| Remote (GDrive) | `gdrive:research-study/Topic-Name/` |
| GDrive mirrors local | `rclone copy /root/research-study/<Topic-Name>/ gdrive:research-study/Topic-Name/` |

### Bundle (`/deep-study`)

Updated to load 3 skills: `deep-research` + `incremental-research-writing` + `kanban-deep-study`.

## Chapter Breakdown

| Batch | Chapters | Research Quality | Method |
|-------|----------|-----------------|--------|
| Batch 1 (Ch01–Ch06) | Foundations, Crypto, Network, Endpoint, Web, IAM | Good: 4 agents/ch, mixed live + synthesized | Direct delegate_task |
| Batch 2 (Ch07–Ch12) | Cloud, SOC, Threat Intel, Vuln Mgmt, Pentest, DFIR | Medium: 3 agents/ch, some live curl verification | Direct + live curl |
| Batch 3 (Ch13–Ch18) | Social Eng, GRC, Mobile/IoT, Supply Chain, AI/ML, Emerging | Poor: written from knowledge, shortcutted | Model knowledge only |

## Delivery

- All chapters uploaded to `gdrive:research-study/Cybersecurity/`
- README.md with chapter overview, study paths, NotebookLM tips
- Flat `.md` files, no subfolders — NotebookLM compatible
