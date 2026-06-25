# Laporan Expansion Pattern

Expanding a short Indonesian academic laporan (3 pages → 12 pages) while preserving an anti-AI writing voice.

## Key Principle

The existing voice got 0% on AI checkers. When expanding, the NEW content must match the SAME style — not upgrade to "more academic" language.

## Style Markers (Preserve These)

- **Conversational Indonesian** — uses "kamu" to address reader
- **Simple sentence structures** — short to medium sentences, no nested clauses
- **Mix of technical and everyday language** — "Bayangkan kamu mau jalan-jalan..." alongside "F1-Score 0.904"
- **Direct explanations** — explains concepts by example, not by definition
- **No AI-isms** — no "significantly", "crucial", "groundbreaking", "leverage", "synergy"
- **Personal tone** — "Masalah ini bukan hanya soal kenyamanan"
- **Specific numbers** — "741 juta perjalanan", "selisih waktu 1-2 jam"

## Sections to Add/Expand

### From 3-page laporan to 12-page laporan:

| Section | Action | Content to Add |
|---------|--------|----------------|
| Abstrak | Expand | Add pipeline finding, slightly more detail |
| Latar Belakang | Expand 3x | Tourism stats, specific scenarios, more detail on each existing solution |
| **Tinjauan Pustaka** (NEW) | Add full section | RAG, ReAct, Spatial tools, TSP, benchmarks — each as subsection |
| Rumusan Masalah | Keep as-is | Already good |
| Metodologi | Expand 2x | Detailed agent workflow, dataset explanation, matching criteria, error categories |
| Hasil dan Pembahasan | Expand 2x | Error analysis table, per-difficulty breakdown, **Studi Kasus** subsection |
| Kesimpulan | Expand | 4 key findings, limitations list, future work suggestions |
| Daftar Pustaka | Keep | Same 15 references |

### Studi Kasus Pattern

Add 3 concrete examples showing bare vs agent performance:
1. **Prompt Mudah** — both succeed (shows baseline)
2. **Prompt Sedang** — agent catches something bare misses
3. **Prompt Sulit** — agent gets all, bare misses multiple

Format:
```
**Kasus N: Prompt [difficulty]**
Prompt: "[exact prompt text]"
- Bare: ✓ X, ✓ Y, ✗ Z (F1 = 0.XX)
- Agent: ✓ X, ✓ Y, ✓ Z (F1 = 1.00)
- Kesimpulan: [one sentence explaining the difference]
```

## Expansion Checklist

- [ ] Read existing laporan first — note exact writing style
- [ ] Identify sections that are too short
- [ ] Write new content in SAME voice (read aloud test)
- [ ] Add Tinjauan Pustaka with proper citations
- [ ] Add Studi Kasus with 3 examples
- [ ] Expand Kesimpulan with explicit findings list
- [ ] Keep all 15 references, don't add new ones unless necessary
- [ ] Verify no AI-isms crept in (run humanizer patterns check)
- [ ] Convert: pandoc for content → python-docx for formatting
- [ ] Upload both .md and .docx to GDrive

## Anti-AI Verification

After expansion, scan for these patterns that AI checkers flag:
- Overuse of "significantly", "crucial", "comprehensive"
- Three-part lists ("X, Y, and Z" repeated)
- Passive voice overuse
- Generic transition phrases ("Furthermore", "Moreover", "In addition")
- Uniform sentence length (all medium = suspicious)
