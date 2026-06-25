---
name: indonesian-course-reports
description: "Write Indonesian academic course reports (laporan) — casual tone, personal voice, avoid AI detection."
version: 1.0.0
author: Hermes Agent
tags: [writing, academic, indonesia, laporan, ai-detection]
---

# Indonesian Course Reports (Laporan)

Write Indonesian academic course reports with casual, personal tone that passes AI detection tools.

## Core Principle

**Laporan ≠ Paper.** A "laporan" for Indonesian university courses (like Metode Penelitian) is a PROJECT REPORT, not an academic research paper. It should read like you're explaining what you did to your lecturer — personal, casual, direct.

## Style Rules

### Tone
- Use **"Saya"** (I) not passive voice
- Casual, conversational Indonesian
- Like explaining to your lecturer: "Saya coba ini, hasilnya begini"
- Mix technical terms with everyday language
- Use "nggak" instead of "tidak" in casual sections
- Use "kamu" to address reader when appropriate

### Structure
```
1. Latar Belakang (why you did this)
   - Urgensi (real-world problem, personal motivation)
   - Existing Solution (what others did)
   - Research Gap (what's missing)
2. Rumusan Masalah & Tujuan (what you're solving)
3. Tinjauan Pustaka (literature review — keep simple)
4. Metodologi (what you built/did)
5. Hasil dan Pembahasan (results + analysis)
6. Simpulan (conclusions)
7. Daftar Pustaka (references)
```

### Anti-AI Detection
- Add personal observations: "Saya coba hitung...", "Kemungkinan karena..."
- Vary sentence length (short + long mix)
- Use informal transitions: "Nah", "Jadi", "Tapi ternyata"
- Include specific examples and case studies
- Avoid repetitive structure across sections
- Don't over-explain simple concepts

## Proposal vs Laporan

**Proposal** (Capstone, Skripsi) = formal, structured, follows template exactly. Uses "Kelompok" not "Saya". Has specific BAB structure mandated by faculty.

**Laporan** (course reports) = casual, personal voice, "Saya" tone. See style rules above.

### Capstone Proposal BAB Structure

```
BAB I. PENDAHULUAN
  1.1 Latar Belakang
  1.2 Rumusan Masalah
  1.3 Batasan Masalah
  1.4 Tujuan
  1.5 Manfaat

BAB II. ANALISIS KEBUTUHAN DAN PERANCANGAN
  2.1 Analisis Kebutuhan
    - Requirement Gathering (wawancara, observasi, kuesioner, studi literatur)
    - Requirement Analysis (persona, user journey map, prioritas)
    - Daftar Kebutuhan (fungsional + non-fungsional)
  2.2 Perancangan
    - Arsitektur Sistem
    - Use Case Diagram
    - ERD (Entity Relationship Diagram)
    - Wireframe
    - Site Map
    - Activity Diagram
    - Alur Aplikasi

BAB III. RENCANA CAPSTONE PROJECT
  3.1 Tahapan
  3.2 Timeline (Gantt Chart)
  3.3 Alat dan Bahan
  3.4 Anggaran (opsional)
```

### Diagram Types for Proposals

| Diagram | Tool | Purpose |
|---------|------|---------|
| Use Case | matplotlib patches | Aktor + use case椭圆 + garis koneksi |
| ERD | matplotlib FancyBboxPatch | Tabel entitas + field + relasi |
| Wireframe | matplotlib (phone frame) | Rancangan UI halaman |
| Site Map | matplotlib tree | Struktur navigasi |
| Activity Diagram | matplotlib flowchart | Alur kerja |

See `references/diagram-patterns.md` for matplotlib code templates.
See `references/capstone-bab2-patterns.md` for BAB 2 content patterns (requirements, personas, ERD explanations).

## Common Mistakes (Pitfalls)

1. **Writing like a paper** — Passive voice, formal structure, no personal voice
2. **Over-explaining** — Keep it concise, trust the reader understands basics
3. **Missing personal touch** — Add "Saya menemukan...", "Yang menarik adalah..."
4. **Too much jargon** — Explain technical terms in simple Indonesian
5. **Confusing proposal with laporan** — Proposal follows faculty template strictly, laporan is casual
6. **Skipping diagrams** — Proposals REQUIRE diagrams (Use Case, ERD, Wireframe). Don't describe in words what should be a figure.

## Template Pattern

```markdown
# Laporan [Course Name]

**Nama:** [Your Name]
**NIM:** [Your NIM]
**Mata Kuliah:** [Course]

## 1. Latar Belakang

Pernah nggak sih kamu [relatable problem]? Dari masalah inilah saya tertarik untuk [what you built].

## 2. Rumusan Masalah & Tujuan

Dari latar belakang di atas, saya merumuskan [research questions].

## 3. Tinjauan Pustaka

[Simple explanations of related work, not too formal]

## 4. Metodologi

Saya mendesain [system] dengan [approach].

## 5. Hasil dan Pembahasan

[Results with tables, analysis with personal observations]

## 6. Simpulan

Dari penelitian ini, saya mendapat beberapa temuan:
1. [Finding with personal interpretation]
2. [Finding]

## Daftar Pustaka

[Standard academic references]
```

## File Format

- Use `.md` for source, convert to `.docx` via pandoc
- Apply formatting: Times New Roman 12pt, 1.5 spacing, 3cm margins
- Upload both `.md` and `.docx` to GDrive

### Creating DOCX with Embedded Diagrams

For academic documents requiring diagrams (proposals, laporan, skripsi), use `python-docx` + `matplotlib`:

```bash
uv pip install python-docx matplotlib  # PEP 668 safe
```

**Pattern:**
1. Create diagrams as PNG with matplotlib (Use Case, ERD, Wireframes, etc.)
2. Build DOCX with python-docx, embedding diagrams via `run.add_picture(path, width=Inches(5.0))`
3. Add captions as centered italic text below each image

**Key formatting:**
```python
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

# Margins
section.top_margin = Cm(2.54)
section.left_margin = Cm(3.18)

# Font
run.font.name = 'Times New Roman'
run.font.size = Pt(12)

# Indent
p.paragraph_format.first_line_indent = Cm(1.25)

# Centered image
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run()
run.add_picture('diagram.png', width=Inches(5.0))
```

**Pitfall:** pandoc (`pandoc input.md -o output.docx`) produces basic formatting only. For polished submissions with embedded diagrams, use python-docx directly.

## Verification

After writing, check:
- Does it sound like a student report, not a paper?
- Are there personal observations ("Saya menemukan...")?
- Is the tone conversational?
- Would it pass AI detection? (target ≤5%)
