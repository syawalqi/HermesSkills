# ARAHIN Project Audit Example

Completed audit of all ARAHIN artifacts across GDrive, VPS, and Obsidian.

## Locations Searched

- **GDrive**: `gdrive:Hermes-Profiles/researcher/ARAHIN/`
- **VPS**: `/root/arahin/` (Go codebase), `/root/Obsidian/Research/`
- **Obsidian**: `/root/Obsidian/Research/ARAHIN*.md`

## Final GDrive Structure (as of 2026-06-12)

```
ARAHIN/
├── paper/
│   ├── paper_arahin_ieee.md           # Main paper (33 KB, Indonesian, IEEE)
│   ├── Paper_ARAHIN_IEEE.docx         # Docx version (50 KB)
│   ├── Paper Writing ARAHIN IEEE Draft.md  # Short draft outline
│   └── v2-rebuild/
│       ├── paper_arahin_rebuild.md    # Pipeline vs Agent framing (22 KB)
│       └── README.md
├── research/
│   ├── lit-review/
│   │   ├── ARAHIN Verified Papers.md
│   │   ├── ARAHIN Gap Revalidation.md
│   │   └── ARAHIN Gap Validity Double-Check.md
│   └── implementation/
│       ├── ARAHIN Implementation Guide.md       # From v2-rebuild
│       ├── ARAHIN Implementation Guide v1-v4.md # Evolution of guides
│       └── ARAHIN Implementation Plan.md
└── output/
    └── course-submissions/
        ├── pertemuan11.docx          # Lab report (implementation & testing)
        └── Kegiatan6-Perancangan_ARAHIN.docx  # Full research proposal + lit review
```

## Key Files Summary

| File | Size | Content |
|------|------|---------|
| paper_arahin_ieee.md | 33 KB | Main paper: Spatial-RAG + ReAct agent framing. Sec I-IV written, V-VI placeholders |
| pertemuan11.docx | 42 KB | Lab report: implementation status, all 6 eval configs, project structure |
| Kegiatan6.docx | 54 KB | Research proposal: 15-paper lit review, problem formulation, MSNTB dataset design |
| paper_arahin_rebuild.md | 22 KB | Alternative framing: Pipeline vs Agent comparison (stripped Spatial-RAG) |

## Paper Status

- **Title**: ARAHIN: Spatial Retrieval-Augmented Generation dan Tool-Calling LLM Agent untuk Ekstraksi Waypoint Multi-Stop dan Optimasi Rute
- **Language**: Indonesian (IEEE format)
- **Sections I-IV**: Written (intro, related work, system design, evaluation method)
- **Sections V-VI**: Placeholders (experiments not run)
- **Dataset**: MSNTB (100 prompts, Jabodetabek + Yogyakarta, 2-5 stops)
- **2 RQs**: Waypoint extraction accuracy (P/R/F1) + Route quality vs Google Maps/OR-Tools

## Previous Memory Description (STALE)

Memory previously described ARAHIN as "Pipeline vs Agent comparative study" — this was based on the v2-rebuild paper, not the main paper which frames ARAHIN around Spatial-RAG + ReAct. Updated memory on 2026-06-12.

## Actual System State (2026-06-12)

- **Web server**: Live on :9122 (`arahin-web.service`, 12.7MB RAM, running since June 10)
- **Bare mode**: ✅ Works (2.8s response, finds waypoints correctly)
- **Pipeline mode**: ❌ Crashes — geocoded "kopi" to South Africa, then panic index out of range in `cmd/route.go:110`
- **Agent mode**: ❌ 401 auth error — different API path, key not wired to agent endpoint
- **Experiments**: Never run. MSNTB dataset (100 prompts) does not exist yet. Section V of paper is placeholder.
- **Conclusion**: System is live but only bare mode actually works. Benchmarking requires fixing pipeline crash + agent auth, or writing a Python benchmark script that calls the API directly.
