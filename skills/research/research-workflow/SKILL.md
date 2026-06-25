---
name: research-workflow
title: Academic Research Workflow
description: "Multi-location artifact search, GDrive as source of truth, research project organization."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [Research, GDrive, rclone, Paper, Academic, Organization, Audit]
    category: research
    related_skills: [arxiv, obsidian, ocr-and-documents, google-workspace]
    requires_toolsets: [terminal, file]
---

# Academic Research Workflow

How to search, organize, and manage academic research artifacts across GDrive, VPS, and Obsidian. The user's convention: **GDrive = source of truth for research notes/papers**. GitHub = code backup only. Obsidian = personal knowledge base (synced to GDrive).

## When to Use

- User asks about a research project ("what do we know about X", "find the paper")
- Searching for project artifacts (papers, drafts, notes, datasets)
- Organizing research materials on GDrive
- Auditing all locations for project files

## Core Principle: Multi-Location Search

Research artifacts live in multiple places. Always search ALL of them before answering:

| Location | What's There | How to Search |
|----------|-------------|---------------|
| **GDrive** (source of truth) | Papers, drafts, research notes, output | `rclone lsl gdrive: \| grep -i <term>` |
| **VPS filesystem** | Code, configs, local copies | `find /root -iname '*<term>*' -type f` |
| **Obsidian vault** | Meeting notes, research summaries, debate logs | `find /root/Obsidian -iname '*<term>*' -type f` |

### Audit Pattern

When asked about a research project, run all three searches in parallel:

```bash
# 1. GDrive
rclone lsl gdrive: 2>&1 | grep -i <project_name>

# 2. VPS
find /root -iname '*<project_name>*' -not -path '*/.git/*' -not -path '*/node_modules/*' -type f 2>/dev/null

# 3. Obsidian
find /root/Obsidian -iname '*<project_name>*' -type f 2>/dev/null
```

Then filter results to identify:
- **Paper drafts** (.md, .docx, .tex) — the actual paper
- **Course submissions** (.docx) — academic deliverables
- **Research notes** (.md) — lit review, gap analysis, implementation guides
- **Code** (source files) — the working implementation

## GDrive Organization Convention

Research projects on GDrive follow this folder structure:

```
Hermes-Profiles/researcher/<PROJECT>/
├── paper/                    # Paper drafts and final versions
│   └── v2-rebuild/          # Alternative framings (if any)
├── research/
│   ├── lit-review/          # Literature review, gap analysis, verified papers
│   └── implementation/      # Implementation guides, plans, architecture docs
└── output/
    └── course-submissions/   # Academic deliverables (lab reports, proposals)
```

### Creating This Structure

```bash
BASE="gdrive:Hermes-Profiles/researcher/<PROJECT>"
rclone mkdir "$BASE/paper"
rclone mkdir "$BASE/research/lit-review"
rclone mkdir "$BASE/research/implementation"
rclone mkdir "$BASE/output/course-submissions"
```

### Moving Files into Structure

```bash
rclone moveto "gdrive:<old_path>" "gdrive:<new_path>" --timeout 30s
```

**Pitfall**: GDrive moves can be slow. Use `--timeout 30s` and retry failures — they usually succeed on second attempt.

## Pulling Files from GDrive

```bash
# Pull to /tmp for reading
rclone copy gdrive:<remote_path> /tmp/ --progress

# Then read with appropriate tool:
# .md → read_file
# .docx → zipfile stdlib (see ocr-and-documents skill for PEP 668 fallback)
# .pdf → web_extract or pymupdf
```

## Reading .docx Without pandoc

When PEP 668 blocks `pip install python-docx`, use stdlib:

```python
import zipfile, xml.etree.ElementTree as ET
with zipfile.ZipFile(path) as z:
    xml_content = z.read('word/document.xml')
tree = ET.fromstring(xml_content)
ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
for p in tree.findall('.//w:p', ns):
    line = ''.join(r.text or '' for r in p.findall('.//w:t', ns))
    if line.strip():
        print(line)
```

Extracts paragraph text only. See `ocr-and-documents` skill for full details.

## Creating a README for Browsability

When organizing a GDrive research folder, add a top-level `README.md` so the user can quickly see what's there without opening every file:

```bash
rclone copy /tmp/README.md gdrive:Hermes-Profiles/researcher/<PROJECT>/README.md
```

Include: project title, status, folder structure, key file summaries, research questions.

## Revising a Markdown Paper (Systematic Reference Changes)

When a paper needs references removed/replaced across multiple sections (e.g., removing a baseline, changing model count), use `patch()` tool with sequential find-and-replace. Pattern:

1. Search for all occurrences: `search_files(pattern, path=paper_path)`
2. Apply patches in batches using `execute_code` with `hermes_tools.patch()`:
   ```python
   from hermes_tools import patch
   for old, new in replacements:
       patch(paper_path, old, new)
   ```
3. Verify no stale references remain: `search_files(pattern="Google Maps", path=paper_path)`
4. Upload to GDrive: `rclone copy local.md gdrive:path/` (note: copy to directory, not file — see pitfall #7)

**For large section replacements** (e.g., filling in an entire Results section), bypass hermes_tools and use direct Python I/O — it's more reliable for multi-line replacements:
```python
with open(path, "r", encoding="utf-8") as f:
    content = f.read()
content = content.replace(old_section_placeholder, new_section_content)
with open(path, "w", encoding="utf-8") as f:
    f.write(content)
```

**Pitfall:** Remaining references in unrelated sections (e.g., "Google Maps" in intro describing current practice) are fine to keep — they provide context, not baseline comparisons.

## Running LLM Benchmarks

For CLI-based benchmarks (multiple configs × multiple prompts), see `references/llm-benchmark-pattern.md` for:
- Dataset format (MSNTB-style JSON)
- Runner pattern (subprocess + parse)
- Scoring logic (P/R/F1 with haversine matching)
- Pitfalls (env var export, timeouts, redaction)

## Academic Integrity Flagging

When helping with coursework/assignments, check the submission requirements for academic integrity rules. If the assignment says "original student work" or "not AI-generated" (common in Indonesian courses: "karya mahasiswa", "bukan AI"), flag it proactively:

- **Data/results are fine** — benchmark results, code output, and analysis are real artifacts from the student's project
- **Writing must be the student's** — AI-generated prose in the paper/report violates integrity rules
- **Best approach:** Provide a clean data reference sheet (tables, scores, key findings) and let the student write the analysis themselves
- **Don't** silently produce a complete paper and hand it over for submission

This is an ethical boundary, not a technical limitation. Always flag it even if the user gives "full clearance" — the clearance doesn't override course rules.

### AI Detection vs Plagiarism Detection

Turnitin has TWO separate features — don't confuse them:
- **Plagiarism detection** — checks against published papers, student submissions, web content
- **AI writing detection** — specifically detects AI-generated text (separate module, may not be included in all campus subscriptions)

Assignments asking for "hasil ai checker" want the **AI writing detection** score, not just plagiarism. If campus Turnitin doesn't have AI detection, alternatives: GPTZero (gptzero.me), ZeroGPT (zerogpt.com), Scribbr AI Checker.

## Paper Restructuring (IEEE → Course Format)

Indonesian courses often require a specific structure different from IEEE format. Common mapping:

**IEEE format** → **Course format**:
- Pendahuluan → Latar Belakang (A. Urgensi, B. Existing Solution, C. Research Gap)
- Penelitian Terkait → merged into Latar Belakang.B
- RQs from Pendahuluan → Rumusan Masalah & Tujuan
- Perancangan Sistem + Metode Evaluasi → Metodologi
- Hasil dan Pembahasan → same
- Kesimpulan → same

**Latar Belakang must have 3 explicit subsections:**
1. **Urgensi** — why the topic matters (current manual approach, problems)
2. **Existing Solution** — what exists (literature review, related work, benchmarks)
3. **Research Gap** — what's missing (the gap your work fills)

**Steps:**
1. Read the IEEE paper and identify content blocks
2. Map each block to the course structure
3. Rewrite headers (## I. PENDAHULUAN → ## Latar Belakang)
4. Remove IEEE-specific elements (horizontal rules, "Sisa paper ini diorganisasikan..." paragraph)
5. Renumber tables sequentially
6. Fix any references to removed content (e.g., "keenam konfigurasi" → "ketiga" when dropping model tiers)
7. Verify all placeholder text is replaced

See `references/paper-restructuring.md` for the full mapping pattern.

## Creating Formatted DOCX

For course submissions requiring `.docx`, use `python-docx` (install via `uv pip install python-docx` if PEP 668 blocks pip):

```python
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document()
# Page margins
for section in doc.sections:
    section.top_margin = Cm(2.54)
    section.left_margin = Cm(3.18)

# Add formatted content
p = doc.add_paragraph()
run = p.add_run("Title")
run.bold = True
run.font.name = 'Times New Roman'
run.font.size = Pt(16)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER

doc.save("output.docx")
```

**Pitfall:** pandoc (`pandoc input.md -o output.docx`) converts markdown to docx but produces basic formatting. For polished submissions (tables with grid lines, proper fonts, margins), use the **two-step workflow** below.

### Two-Step DOCX Formatting (pandoc + python-docx)

1. **pandoc for content** — converts markdown to docx with proper structure (headings, tables, lists):
   ```bash
   pandoc input.md -o output.docx --from markdown --to docx
   ```

2. **python-docx for formatting** — iterates paragraphs and applies fonts, spacing, margins:
   ```python
   from docx import Document
   doc = Document('output.docx')
   for para in doc.paragraphs:
       for run in para.runs:
           run.font.name = 'Times New Roman'
           run.font.size = Pt(12)
       # Check style by para.style.name, NOT doc.styles['Heading 1']
       # pandoc sometimes creates styles that can't be looked up by name
       if para.style.name == 'Heading 1':
           for run in para.runs:
               run.font.size = Pt(14)
               run.font.bold = True
   ```

**Pitfall:** `doc.styles['Heading 1']` may raise KeyError even when the style exists in the document. Always iterate `doc.paragraphs` and check `para.style.name` instead of looking up styles directly.

**Standard formatting for Indonesian academic submissions:**
- Font: Times New Roman 12pt (body), 14pt (Heading 1), 12pt bold (Heading 2/3)
- Line spacing: 1.5
- Margins: 2.5cm top/bottom, 3cm left/right
- Tables: 10pt font, single spacing

## Pitfalls

0. **hermes_tools read_file/write_file quirks.** `read_file()` returns `{"content_returned": ...}` not `{"content": ...}`, and the value can be a `bool` instead of a string. For large file edits (e.g., replacing an entire paper section), bypass hermes_tools and use direct Python I/O:
   ```python
   with open(path, "r", encoding="utf-8") as f:
       content = f.read()
   content = content.replace(old, new)
   with open(path, "w", encoding="utf-8") as f:
       f.write(content)
   ```
   The `patch()` tool works for small targeted edits but can struggle with large multi-line replacements.

1. **Don't assume project identity from memory alone.** Memory may be stale or describe an earlier version. Always verify by reading the actual codebase/docs before describing a project. (e.g., ARAHIN started as a route planner but the Go codebase still contained Flare VPS agent code — memory described the VPS agent, not the route planner.)

2. **Test actual functionality before claiming something "works."** A running service doesn't mean all features work. In ARAHIN, the web server was live on :9122 but only bare mode functioned — pipeline crashed (index out of range) and agent had 401 auth errors. Always run a quick smoke test on each mode/endpoint before committing to a plan that depends on them.

3. **GDrive `rclone moveto` can timeout.** Default timeout is short. Use `--timeout 30s` and retry failed moves — they often succeed on retry.

4. **Empty directories on GDrive are harmless.** `rclone rmdir` can be slow on GDrive. Don't block on cleanup — empty dirs don't cause issues.

5. **Search is case-insensitive on GDrive via grep but case-sensitive on VPS via find.** Use `-iname` for VPS searches to match both cases.

6. **Plan-paper alignment for benchmark plans.** Before executing a benchmark plan, cross-check it against the paper's evaluation methodology (Section IV, evaluation tables). Common gaps: (a) plan covers only one model tier but paper promises multiple (e.g., Flash + Pro = 600 calls, not 300); (b) paper lists baselines the plan doesn't include (e.g., Google Maps as RQ2 baseline but plan says "no Google Maps"). Always verify: how many configurations does the paper define? How many LLM calls does the full matrix require? Which baselines are promised? See `references/llm-benchmark-pattern.md` for the pre-execution checklist.

7. **rclone copy file→file on GDrive.** `rclone copy local.md gdrive:path/file.md` fails with "is a file not a directory" when the destination already exists. Copy to the directory instead: `rclone copy local.md gdrive:path/` — the file keeps its original name.

8. **rclone nested folder creation.** When `rclone copy /local/file.txt gdrive:path/file.txt` and the destination path includes the filename, rclone may create a nested folder (e.g., `file.txt/file.txt`). Always copy to the directory: `rclone copy /local/file.txt gdrive:path/`. If nested files already exist, use `rclone moveto` to flatten them.

9. **GDrive reorganization pattern.** When reorganizing a messy GDrive folder:
   - First audit: `rclone ls --max-depth N gdrive:path/ | awk '{print $2}'` to see full tree
   - Identify: duplicates (same file in multiple folders), loose files (belong elsewhere), empty dirs
   - Use `rclone moveto` for server-side moves (no bandwidth, fast)
   - Use `rclone copy` + `rclone delete` when moveto times out
   - Some files can't be deleted by rclone (user-uploaded via web UI) — ask user to delete manually
   - `rclone ls` can timeout on large folders — use `--max-depth` to limit depth
