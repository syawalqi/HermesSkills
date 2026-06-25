#!/usr/bin/env python3
"""
Deep Paper Runner — deterministic kanban initializer for academic paper generation.

Usage:
  python3 deep-paper-runner.py \\
    --topic "Your Paper Title" \\
    --slug your-paper-slug \\
    --workspace /root/research-paper/your-paper-slug/ \\
    --sections-file /root/research-paper/your-paper-slug/sections.json \\
    --deliver telegram:5306821896

Part of the deep-paper skill. Called by the LLM after Phase 0 scope approval.
Takes the LLM out of the critical path — all cards created atomically,
watchdog starts, then the kanban dispatcher runs everything.

Architecture:
  PHASE 1 — Lit Review (1 researcher → 1 review)
  PHASE 2 — Per-section chain (each: research → write → review)
  PHASE 3 — Compiler (reads all sections, merges into final paper)
            → Upload → Cleanup
"""

import argparse
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import textwrap
import time
from datetime import datetime, timezone


# ── Config ─────────────────────────────────────────────────────────────
HERMES_HOME = os.path.expanduser("~/.hermes")
SCRIPTS_DIR = os.path.join(HERMES_HOME, "scripts")
WATCHDOG_SOURCE = os.path.join(
    HERMES_HOME, "skills", "research", "deep-paper", "scripts", "kanban-watchdog.py"
)

PROFILES = ["researcher", "writer", "reviewer"]

DEFAULT_RUNTIME_SEC = {
    "lit-research": 7200,    # Phase 1 lit review gets 2h — lots of delegation
    "section-research": 1800, # Phase 2 section research: 30m
    "write": 1800,            # Section writing: 30m
    "review": 900,            # Review: 15m
    "compiler": 3600,         # Compiler reads all sections + writes: 1h
    "upload": 1800,           # Upload: 30m
    "cleanup": 900,           # Cleanup: 15m
}

# Section order for Phase 2 (excluding Lit Review)
# Introduction is intentionally LAST — written after all other sections
SECTION_ORDER = [
    (1, "methodology",   "Methodology"),
    (2, "results",       "Results"),
    (3, "discussion",    "Discussion"),
    (4, "conclusion",    "Conclusion"),
    (5, "introduction",  "Introduction"),
]

# Per-section card body templates
SECTION_RESEARCH_BODY = textwrap.dedent("""\
    ## Section {num} Research: {section}

    **Focus:** {focus}

    This is Phase 2 — section-specific research extending the literature review.

    1. Read `findings/lit-review.md` (the Phase 1 foundation)
    2. Do 2-3 targeted web searches for {type}-specific academic sources
    3. Write findings to `findings/section-{type}.md`

    ⚠ Use batch delegate_task — do NOT use background=True.
""")

SECTION_WRITE_BODY = textwrap.dedent("""\
    ## Section {num} Write: {section}

    **Type:** {type}

    Read findings:
    - `findings/section-{type}.md` (section-specific research)
    - `findings/lit-review.md` (cross-reference citations)
    - `sections/{prev:02d}-*.md` (previous section for continuity){prev_skip}

    Write section to `sections/{num:02d}-{type}.md` with academic structure.
    APA 7th edition in-text citations: (Author, Year).
    Minimum 500 words. Formal academic tone.
""")

SECTION_REVIEW_BODY = textwrap.dedent("""\
    ## Section {num} Review: {section}

    Quality gate for {type} section.

    1. Check `findings/section-{type}.md` — 3+ new sources
    2. Check `sections/{num:02d}-{type}.md` — academic structure, APA citations
    3. Verify 3+ in-text citations, all traceable to findings files
    4. No fabricated citations, no placeholders, formal academic tone
    Pass/Fail with specific evidence.
""")


# ── Helpers ────────────────────────────────────────────────────────────

def eprint(*args, **kwargs):
    print(*args, file=sys.stderr, **kwargs)


def shq(s):
    """Simple shell-quote: wrap in single quotes, escape single quotes inside."""
    return "'" + s.replace("'", "'\\''") + "'"


def run(cmd, timeout=30, check=True):
    """Run a shell command and return (returncode, stdout, stderr)."""
    result = subprocess.run(
        cmd, shell=True, capture_output=True, text=True, timeout=timeout
    )
    if check and result.returncode != 0:
        eprint(f"ERROR: {cmd}")
        eprint(result.stderr.strip())
        sys.exit(1)
    return result.returncode, result.stdout.strip(), result.stderr.strip()


def make_card_id(slug, num, card_type):
    """Deterministic card ID: t_ + first 8 hex chars of hash."""
    raw = f"paper:{slug}:s{num:02d}:{card_type}"
    h = hashlib.md5(raw.encode()).hexdigest()[:8]
    return f"t_{h}"


def card_type_label(card_type):
    """Human-readable action label for a card type."""
    labels = {
        "research": "Research",
        "write": "Write",
        "review": "Review",
        "compiler": "Compile",
        "upload": "Upload",
        "cleanup": "Cleanup",
    }
    return labels.get(card_type, card_type.capitalize())


# ── Card Body Generators ───────────────────────────────────────────────

def lit_review_research_body(topic, focus, workspace):
    """Phase 1 Lit Review research card."""
    ws = workspace.rstrip("/") + "/"
    return textwrap.dedent(f"""\
        ## Phase 1: Literature Review

        **Focus:** {focus}

        Comprehensive academic literature review for: {topic}

        Decompose into 5-7 sub-topics. Delegate each via delegate_task(tasks=[...]).
        Subagents write raw findings to `{ws}research/lit-review/`.
        Then consolidate ALL subagent outputs into:
        - `{ws}findings/lit-review.md` — with full source table (20+ academic sources)
        - `{ws}findings/references.bib` — BibTeX citations with DOIs

        Priority: peer-reviewed journals, conference proceedings, academic books.
        Minimum 20 sources across 3+ domain types.

        ⚠ Use batch delegate_task — do NOT use background=True.
    """)


def lit_review_review_body(workspace):
    ws = workspace.rstrip("/") + "/"
    return textwrap.dedent(f"""\
        ## Phase 1 Review: Literature Review

        Quality gate for the comprehensive literature review.

        1. Check `{ws}findings/lit-review.md` — 20+ academic sources, 3+ domain types
        2. Check `{ws}findings/references.bib` — well-formed BibTeX
        3. Check `{ws}research/lit-review/` — subagent raw files exist
        4. No blog posts, forums, or general news as primary sources
        Pass/Fail with specific evidence.
    """)


def compiler_body(topic, workspace):
    ws = workspace.rstrip("/") + "/"
    return textwrap.dedent(f"""\
        ## Phase 3: Compiler — Merge Final Paper

        Read ALL sections from `{ws}sections/*.md`.
        Read `{ws}findings/references.bib` for citation data.

        Write `{ws}paper/final-paper.md`:

        # {topic}
        ## Abstract (150-250 words — written HERE after reading all sections)
        ## 1. Introduction
        ## 2. Literature Review
        ## 3. Methodology
        ## 4. Results
        ## 5. Discussion
        ## 6. Conclusion
        ## References (APA 7th edition, unified, no duplicates)

        Voice unification:
        - Consistent terminology across ALL sections
        - Smooth transitions between sections
        - No contradictions between sections
        - Formal academic tone throughout

        ⚠ This is a WRITE/COMPILE operation — do NOT research or add new content.
    """)


def upload_body(slug, workspace):
    ws = workspace.rstrip("/") + "/"
    return textwrap.dedent(f"""\
        ## Upload & README

        Create README.md with paper overview, section list.
        Upload to GDrive:
          rclone copy {shq(ws)} \\
            gdrive:research-papers/{shq(slug)}/ -v \\
            --include 'paper/*.md' --include 'README.md'
    """)


# ── Validation ─────────────────────────────────────────────────────────

def validate_profiles():
    """Check that required profiles exist and have basic config."""
    missing = []
    for name in PROFILES:
        config_dir = os.path.join(HERMES_HOME, "profiles", name)
        config_file = os.path.join(config_dir, "config.yaml")
        if not os.path.isdir(config_dir):
            missing.append(f"{name} (no profile directory)")
        elif not os.path.isfile(config_file):
            missing.append(f"{name} (no config.yaml)")
        else:
            with open(config_file) as f:
                cfg = f.read()
                if "model:" not in cfg:
                    missing.append(f"{name} (no model config)")

    if missing:
        eprint(f"ERROR: Missing or misconfigured profiles: {', '.join(missing)}")
        eprint("Create them with: hermes profile create <name>")
        eprint("Each profile needs config.yaml with model section + .env with API key")
        sys.exit(1)

    print("  ✓ Profiles: researcher, writer, reviewer configured")


def validate_workspace(workspace):
    """Create workspace directory if needed."""
    for subdir in ["research", "findings", "sections", "paper"]:
        os.makedirs(os.path.join(workspace, subdir), exist_ok=True)
    print(f"  ✓ Workspace: {workspace}")
    print(f"    ├── research/     (subagent raw findings)")
    print(f"    ├── findings/     (consolidated research)")
    print(f"    ├── sections/     (written paper sections)")
    print(f"    └── paper/        (final compiled paper)")


# ── Board Operations ───────────────────────────────────────────────────

def create_board(slug):
    """Create a kanban board (idempotent). Returns the DB path."""
    board_dir = os.path.join(HERMES_HOME, "kanban", "boards", slug)
    db_path = os.path.join(board_dir, "kanban.db")

    if os.path.exists(db_path):
        print(f"  ✓ Board '{slug}' already exists (reusing)")
        return db_path

    rc, out, err = run(f"hermes kanban boards create {shq(slug)}", timeout=15)
    if not os.path.exists(db_path):
        eprint(f"ERROR: Board creation failed — {db_path} not found")
        eprint(out)
        eprint(err)
        sys.exit(1)

    print(f"  ✓ Board '{slug}' created")
    return db_path


# ── Card Creation ──────────────────────────────────────────────────────

def batch_create_cards(db_path, sections, slug, workspace):
    """Batch-create all cards + parent links in a single transaction.
    
    Card structure:
      - S00 Research → S00 Review (Lit Review — Phase 1)
      - S00 Review → S01 Research (Phase 2 starts after lit review)
      - Each section N: Research → Write → Review
      - Each Review(N) → Research(N+1) (overlapping serial chain)
      - Last Review → Compiler → Upload → Cleanup
    """
    card_ids = {}

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=OFF")

    try:
        now = int(time.time())

        # ── Pass 1: Insert ALL cards ──
        cards = []

        # --- Section 0: Lit Review ---
        lid0 = make_card_id(slug, 0, "research")
        card_ids[(0, "research")] = lid0
        cards.append((
            lid0,
            "Lit Review Research: Literature Review",
            lit_review_research_body(
                sections[0].get("topic", slug),
                sections[0].get("focus", ""),
                workspace
            ),
            "researcher",
            "ready",  # No dependencies — starts immediately
            DEFAULT_RUNTIME_SEC["lit-research"],
            slug, now, "runner", "dir", workspace, 0, 0, 0
        ))

        lid0r = make_card_id(slug, 0, "review")
        card_ids[(0, "review")] = lid0r
        cards.append((
            lid0r,
            "Lit Review Review: Literature Review",
            lit_review_review_body(workspace),
            "reviewer",
            "todo",
            DEFAULT_RUNTIME_SEC["review"],
            slug, now, "runner", "dir", workspace, 0, 0, 0
        ))

        # --- Sections 1-5: Full Research → Write → Review chain ---
        for num, stype, sname in SECTION_ORDER:
            focus = ""
            for s in sections:
                if s.get("type", "").lower() == stype:
                    focus = s.get("focus", "")
                    break

            # Research card
            rid = make_card_id(slug, num, "research")
            card_ids[(num, "research")] = rid
            cards.append((
                rid,
                f"S{num:02d} Research: {sname}",
                SECTION_RESEARCH_BODY.format(
                    num=num, section=sname, type=stype, focus=focus
                ),
                "researcher",
                "todo",
                DEFAULT_RUNTIME_SEC["section-research"],
                slug, now, "runner", "dir", workspace, 0, 0, 0
            ))

            # Write card
            wid = make_card_id(slug, num, "write")
            card_ids[(num, "write")] = wid
            prev = SECTION_ORDER[num - 2][0] if num > 1 else 0
            prev_skip = ""
            if num == 1:
                prev_skip = " — skip (no previous section)"
            cards.append((
                wid,
                f"S{num:02d} Write: {sname}",
                SECTION_WRITE_BODY.format(
                    num=num, section=sname, type=stype,
                    prev=prev, prev_skip=prev_skip
                ),
                "writer",
                "todo",
                DEFAULT_RUNTIME_SEC["write"],
                slug, now, "runner", "dir", workspace, 0, 0, 0
            ))

            # Review card
            revid = make_card_id(slug, num, "review")
            card_ids[(num, "review")] = revid
            cards.append((
                revid,
                f"S{num:02d} Review: {sname}",
                SECTION_REVIEW_BODY.format(
                    num=num, section=sname, type=stype
                ),
                "reviewer",
                "todo",
                DEFAULT_RUNTIME_SEC["review"],
                slug, now, "runner", "dir", workspace, 0, 0, 0
            ))

        # --- Compiler ---
        last_section_num = SECTION_ORDER[-1][0]
        cid = make_card_id(slug, 999, "compiler")
        card_ids[(999, "compiler")] = cid
        cards.append((
            cid,
            "Compiler: Merge Final Paper",
            compiler_body(
                sections[0].get("topic", slug) if sections else slug,
                workspace
            ),
            "writer",
            "todo",
            DEFAULT_RUNTIME_SEC["compiler"],
            slug, now, "runner", "dir", workspace, 0, 0, 0
        ))

        # --- Upload ---
        uid = make_card_id(slug, 999, "upload")
        card_ids[(999, "upload")] = uid
        cards.append((
            uid,
            "Upload & README",
            upload_body(slug, workspace),
            "writer",
            "todo",
            DEFAULT_RUNTIME_SEC["upload"],
            slug, now, "runner", "dir", workspace, 0, 0, 0
        ))

        # --- Cleanup ---
        cleanid = make_card_id(slug, 999, "cleanup")
        card_ids[(999, "cleanup")] = cleanid
        cards.append((
            cleanid,
            "Cleanup Watchdog",
            "Pause the kanban watchdog cron now that the paper is complete.",
            "initiator",
            "todo",
            DEFAULT_RUNTIME_SEC["cleanup"],
            slug, now, "runner", "dir", workspace, 0, 0, 0
        ))

        conn.executemany(
            """INSERT OR IGNORE INTO tasks
               (id, title, body, assignee, status, max_runtime_seconds,
                tenant, created_at, created_by, workspace_kind,
                workspace_path, consecutive_failures, goal_mode, priority)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            cards
        )
        total = len(cards)
        print(f"  ✓ {total} cards inserted")

        # ── Pass 2: Insert parent-child links ──
        links = []

        def add_link(parent_key, child_key):
            parent_id = card_ids.get(parent_key)
            child_id = card_ids.get(child_key)
            if parent_id and child_id:
                links.append((parent_id, child_id))

        # Section 0 Lit Review: Research → Review
        add_link((0, "research"), (0, "review"))

        # Lit Review Review → Section 1 Research (Phase 1 gates Phase 2)
        add_link((0, "review"), (1, "research"))

        # Section 1-5 internal + cross links
        for i, (num, stype, sname) in enumerate(SECTION_ORDER):
            # Internal: Research → Write → Review
            add_link((num, "research"), (num, "write"))
            add_link((num, "write"), (num, "review"))

            # Cross: Review(N-1) → Research(N) and Write(N)
            # For S1: Review(0) → Research(1) and Write(1)
            # For S2+: Review(N-1) → Research(N) and Write(N)
            if i == 0:
                # S1 depends on Lit Review review being done
                add_link((0, "review"), (num, "write"))
            else:
                prev_num = SECTION_ORDER[i - 1][0]
                add_link((prev_num, "review"), (num, "research"))
                add_link((prev_num, "review"), (num, "write"))

        # Last section Review → Compiler
        add_link((last_section_num, "review"), (999, "compiler"))

        # Compiler → Upload → Cleanup
        add_link((999, "compiler"), (999, "upload"))
        add_link((999, "upload"), (999, "cleanup"))

        conn.executemany(
            "INSERT OR IGNORE INTO task_links (parent_id, child_id) VALUES (?, ?)",
            links
        )
        print(f"  ✓ {len(links)} parent-child links created")

        conn.commit()

    finally:
        conn.close()

    return card_ids


# ── State File ─────────────────────────────────────────────────────────

def save_state(workspace, slug, sections, card_ids):
    """Save study-state.json for resumability."""
    state = {
        "slug": slug,
        "topic": sections[0].get("topic", "") if sections else "",
        "section_count": len(sections),
        "card_count": len(card_ids),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "sections": sections,
        "cards": {},
    }

    for key, cid in card_ids.items():
        if len(key) == 2:
            num, ctype = key
            state["cards"][f"{num}_{ctype}"] = {
                "id": cid, "type": ctype, "section": num,
            }
        else:
            ctype = key[0]
            state["cards"][ctype] = {
                "id": cid, "type": ctype, "section": None,
            }

    state["card_map"] = {v["id"]: k for k, v in state["cards"].items()}

    path = os.path.join(workspace, "study-state.json")
    with open(path, "w") as f:
        json.dump(state, f, indent=2)

    print(f"  ✓ State saved: {path}")
    return path


# ── Watchdog ───────────────────────────────────────────────────────────

def setup_watchdog(slug, workspace, deliver):
    """Create a per-paper watchdog wrapper + cron job."""
    wrapper_path = os.path.join(SCRIPTS_DIR, f"paper-{slug}-watchdog.sh")
    wrapper_content = textwrap.dedent(f"""\
        #!/bin/bash
        # Auto-generated by deep-paper-runner.py for paper '{slug}'
        cd /root
        hermes kanban boards switch {shq(slug)} >/dev/null 2>&1
        export KANBAN_BOARD_SLUG={shq(slug)}
        exec python3 {shq(WATCHDOG_SOURCE)}
    """)

    with open(wrapper_path, "w") as f:
        f.write(wrapper_content)
    os.chmod(wrapper_path, 0o755)
    print(f"  ✓ Watchdog wrapper: {wrapper_path}")

    rc, out, err = run(f"hermes cron list", timeout=10, check=False)
    existing = f"paper-{slug}-watchdog" in out

    if existing:
        print(f"  ✓ Watchdog cron already exists (skipping)")
        return

    cron_name = f"paper-{slug}-watchdog"
    script_name = f"paper-{slug}-watchdog.sh"
    cron_cmd = (
        f"hermes cron create "
        f"--name {shq(cron_name)} "
        f"--script {shq(script_name)} "
        f"--deliver {shq(deliver)} "
        f"--no-agent "
        f"{shq('*/20 * * * *')}"
    )

    rc, out, err = run(cron_cmd, timeout=15, check=False)
    if rc == 0:
        print(f"  ✓ Watchdog cron created: every 20min → {deliver}")
    else:
        print(f"  ⚠  Cron creation had issues (rc={rc})")
        print(f"     You can create it manually:")
        print(f"     {cron_cmd}")


# ── Main ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Initialize a deep paper kanban board for any academic topic."
    )
    parser.add_argument("--topic", required=True, help="Paper topic/title")
    parser.add_argument(
        "--slug", required=True,
        help="Board slug (URL-safe, e.g. 'deep-learning-survey')"
    )
    parser.add_argument(
        "--workspace", required=True,
        help="Workspace directory (e.g. /root/research-paper/<slug>/)"
    )
    parser.add_argument(
        "--sections-file", required=True,
        help="JSON file with sections array. Entry 0 = Lit Review, entries 1-5 = sections."
    )
    parser.add_argument(
        "--deliver", default="local",
        help="Delivery target for watchdog notifications (default: local)"
    )
    args = parser.parse_args()

    print(f"╔══════════════════════════════════════════════╗")
    print(f"║  Deep Paper Runner v1.0                      ║")
    print(f"╚══════════════════════════════════════════════╝")
    print(f"")
    print(f"  Topic:     {args.topic}")
    print(f"  Slug:      {args.slug}")
    print(f"  Workspace: {args.workspace}")
    print(f"  Deliver:   {args.deliver}")

    # Load sections
    if not os.path.isfile(args.sections_file):
        eprint(f"ERROR: Sections file not found: {args.sections_file}")
        sys.exit(1)

    with open(args.sections_file) as f:
        sections = json.load(f)

    if not isinstance(sections, list) or len(sections) < 2:
        eprint(f"ERROR: Sections file must contain a JSON array with at least 2 entries")
        eprint(f"  Entry 0: Literature Review (requires: num=0, section, type='lit-review', focus)")
        eprint(f"  Entries 1-5: Methodology, Results, Discussion, Conclusion, Introduction")
        sys.exit(1)

    # Validate section structure
    section_0 = sections[0]
    if section_0.get("type", "").lower() != "lit-review":
        eprint(f"ERROR: First section must have type='lit-review'")
        sys.exit(1)

    # Count cards
    total_cards = 2  # Lit Review (research + review)
    total_cards += len(SECTION_ORDER) * 3  # Each section: research + write + review
    total_cards += 3  # Compiler + Upload + Cleanup

    print(f"")
    print(f"  Sections: {len(sections)} (1 Lit Review + {len(SECTION_ORDER)})")
    print(f"  Cards:    {total_cards}")
    print(f"")

    # ── Step 1: Validate ──
    print(f"📋 Step 1/5: Validation")
    validate_profiles()
    validate_workspace(args.workspace)
    print(f"")

    # ── Step 2: Create board ──
    print(f"📋 Step 2/5: Board creation")
    db_path = create_board(args.slug)
    print(f"")

    # ── Step 3: Batch-create cards ──
    print(f"📋 Step 3/5: Card creation")
    card_ids = batch_create_cards(db_path, sections, args.slug, args.workspace)
    print(f"")

    # ── Step 4: Save state ──
    print(f"📋 Step 4/5: State file")
    save_state(args.workspace, args.slug, sections, card_ids)
    print(f"")

    # ── Step 5: Watchdog ──
    print(f"📋 Step 5/5: Watchdog setup")
    setup_watchdog(args.slug, args.workspace, args.deliver)
    print(f"")

    # ── Summary ──
    print(f"╔══════════════════════════════════════════════╗")
    print(f"║  ✅ Paper initialized!                       ║")
    print(f"╠══════════════════════════════════════════════╣")
    print(f"║  Topic:  {args.topic:<36s} ║")
    print(f"║  Board:  {args.slug:<36s} ║")
    print(f"║  Cards:  {total_cards:<36d} ║")
    print(f"║  Workspace:                                  ║")
    print(f"║    {args.workspace:<36s} ║")
    print(f"║                                              ║")
    print(f"║  Pipeline:                                    ║")
    print(f"║    Phase 1: Lit Review → Review               ║")
    print(f"║    Phase 2: {len(SECTION_ORDER)} sections × research→write→review  ║")
    print(f"║    Phase 3: Compiler → Upload → Cleanup      ║")
    print(f"║  Watchdog: every 20min → {args.deliver:<17s} ║")
    print(f"╚══════════════════════════════════════════════╝")


if __name__ == "__main__":
    main()
