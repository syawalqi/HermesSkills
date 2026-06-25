# Paper Restructuring: IEEE → Course Format

Mapping from IEEE conference paper format to Indonesian course assignment format.

## Header Mapping

| IEEE | Course | Notes |
|------|--------|-------|
| I. PENDAHULUAN | Latar Belakang | Split into A/B/C subsections |
| II. PENELITIAN TERKAIT | (merged into Latar Belakang.B) | Existing Solution subsection |
| III. PERANCANGAN SISTEM | Metodologi | Merge with IV |
| IV. METODE EVALUASI | Metodologi | Merge with III, remove RQs (moved to Rumusan Masalah) |
| V. HASIL DAN PEMBAHASAN | Hasil dan Pembahasan | Same |
| VI. KESIMPULAN | Kesimpulan | Same |

## Latar Belakang Structure (Required)

```
## Latar Belakang

### A. Urgensi
- Why the topic matters
- Current manual approach and its problems
- Why automation/LLM is relevant

### B. Existing Solution
- Literature review / related work
- Existing systems and their limitations
- Comparison table (Tabel 1)

### C. Research Gap
- What's missing in current solutions
- The specific gap this work fills
```

## Rumusan Masalah & Tujuan

```markdown
## Rumusan Masalah & Tujuan

**RQ1:** [First research question]

**RQ2:** [Second research question]

1. **Contribution 1** — description
2. **Contribution 2** — description
3. **Contribution 3** — description
```

## Metodologi

Combine system design (III) and evaluation method (IV):
- A. Arsitektur Sistem
- B. Agent Controller
- C. Tool Set
- D. [Additional system sections]
- E. Route Optimizer
- F. Dataset
- G. Konfigurasi Evaluasi (from IV.B, without RQs)
- H. Metrik (from IV.C)
- I. Baseline (from IV.D)

Remove: Section IV.A (RQs moved to Rumusan Masalah)

## Cleanup Checklist

- [ ] Remove `---` horizontal rules between sections
- [ ] Remove "Sisa paper ini diorganisasikan sebagai berikut..." paragraph
- [ ] Renumber tables sequentially (Tabel 1, 2, 3...)
- [ ] Update all in-text table references
- [ ] Fix placeholder text ([Universitas], [email], [Target Jurnal])
- [ ] Fix any references to removed content (e.g., "keenam konfigurasi" → "ketiga")
- [ ] Bold RQ1 and RQ2 consistently
- [ ] Verify no "Flash/Pro" references remain if only one model was used
