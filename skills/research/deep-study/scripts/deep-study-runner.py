#!/usr/bin/env python3
"""
Deep Study Runner — deterministic kanban initializer for ANY topic.

Usage:
  python3 deep-study-runner.py \\
    --topic "Comprehensive Web Development" \\
    --slug comprehensive-web-development \\
    --workspace /root/research-study/comprehensive-web-development/ \\
    --chapters-file /root/research-study/comprehensive-web-development/chapters.json \\
    --deliver telegram:5306821896

Part of the deep-study skill. Called by the LLM after Phase 0 scope approval.
Takes the LLM out of the critical path — all cards created atomically,
watchdog starts, then the kanban dispatcher runs everything.

What it does:
  1. Validates profiles exist (researcher, writer, reviewer)
  2. Creates workspace directory
  3. Creates kanban board (idempotent)
  4. Batch-creates ALL cards + parent links in one SQLite transaction
  5. Saves study-state.json for resumability
  6. Creates a per-study watchdog wrapper script
  7. Sets up cron watchdog (every 20 min)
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
import uuid
from datetime import datetime, timezone


# ── Config ─────────────────────────────────────────────────────────────
HERMES_HOME = os.path.expanduser("~/.hermes")
SCRIPTS_DIR = os.path.join(HERMES_HOME, "scripts")
WATCHDOG_SOURCE = os.path.join(
    HERMES_HOME, "skills", "research", "deep-study", "scripts", "kanban-watchdog.py"
)

PROFILES = ["researcher", "writer", "reviewer"]

DEFAULT_RUNTIME = {
    "research": "60m",
    "write": "30m",
    "review": "15m",
}

# Map to seconds for DB
DEFAULT_RUNTIME_SEC = {
    "research": 3600,
    "write": 1800,
    "review": 900,
}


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


def make_card_id(slug, ch_num, card_type):
    """Deterministic card ID: t_ + first 8 hex chars of hash."""
    raw = f"{slug}:ch{ch_num:02d}:{card_type}"
    h = hashlib.md5(raw.encode()).hexdigest()[:8]
    return f"t_{h}"


def card_title(ch_num, card_type, topic):
    """Generate a human-readable card title."""
    ch_pad = f"Ch{ch_num:02d}"
    action = {"research": "Research", "write": "Write", "review": "Review"}[card_type]
    return f"{ch_pad} {action}: {topic}"


def card_body(ch_num, card_type, topic, focus, slug, workspace):
    """Generate the card body that the worker profile reads."""
    ch_pad = f"Ch{ch_num:02d}"
    ws = workspace.rstrip("/") + "/"

    if card_type == "research":
        return textwrap.dedent(f"""\
            ## {ch_pad} Research: {topic}

            **Focus:** {focus}

            Decompose into 3-5 sub-topics. Delegate each via delegate_task(tasks=[...]).
            Subagents write raw findings to `{ws}research/ch{ch_num:02d}/`.
            Then consolidate ALL subagent outputs into `{ws}findings/findings_ch{ch_num:02d}.md`
            with proper source table (| # | Title | URL | Domain |).
            ⚠ Use batch delegate_task — do NOT use background=True.
        """)

    elif card_type == "write":
        safe_topic = topic.lower().replace(" ", "-").replace("--", "-").replace("—", "").replace("&", "and")
        safe_topic = safe_topic.strip("-")[:50]
        filename = f"ch{ch_num:02d}-{safe_topic}.md"

        return textwrap.dedent(f"""\
            ## {ch_pad} Write: {topic}

            Read findings: `{ws}findings/findings_ch{ch_num:02d}.md`
            (sub-agent raw files also available at `{ws}research/ch{ch_num:02d}/`)

            Must include: Learning Objectives, numbered sections, Key Takeaways,
            Review Questions (5-7), References with real URLs.
            Save chapter to `{ws}chapters/{filename}`
        """)

    elif card_type == "review":
        return textwrap.dedent(f"""\
            ## {ch_pad} Review: {topic}

            Quality gate:
            1. Check `{ws}findings/findings_ch{ch_num:02d}.md` — 15+ sources, 3+ domains, tool_trace
            2. Check `{ws}research/ch{ch_num:02d}/` for subagent raw findings
            3. Check `{ws}chapters/ch{ch_num:02d}-*.md` for the written chapter
            4. No placeholders, references match findings, structure is coherent
            Pass/Fail with specific evidence.
        """)

    return ""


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
            # Check for API key in profile .env
            env_file = os.path.join(config_dir, ".env")
            if os.path.isfile(env_file):
                with open(env_file) as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "API_KEY" in line:
                            break
            # Light check: config has a model section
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
    os.makedirs(workspace, exist_ok=True)
    print(f"  ✓ Workspace: {workspace}")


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

def batch_create_cards(db_path, chapters, slug, workspace):
    """Batch-create all cards + parent links in a single transaction.
    Returns dict: (ch_num, type) -> card_id
    """
    card_ids = {}

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=OFF")  # faster for bulk insert

    try:
        now = int(time.time())

        # ── Pass 1: Insert all cards ──
        cards = []
        for ch in chapters:
            num = ch["num"]
            topic = ch["topic"]
            focus = ch.get("focus", "")

            for card_type in ["research", "write", "review"]:
                cid = make_card_id(slug, num, card_type)
                title = card_title(num, card_type, topic)
                body = card_body(num, card_type, topic, focus, slug, workspace)

                # Status logic:
                # - Ch01 Research has NO parents → 'ready' (immediately dispatchable)
                # - Everything else → 'todo' (waits for parent completion)
                status = "ready" if (num == 1 and card_type == "research") else "todo"

                # Map card types to actual profile names
                profile_map = {"research": "researcher", "write": "writer", "review": "reviewer"}
                assignee = profile_map.get(card_type, card_type)
                cards.append((
                    cid, title, body, assignee, status,
                    DEFAULT_RUNTIME_SEC[card_type], slug, now,
                    "runner", "dir", workspace, 0, 0, 0
                ))
                card_ids[(num, card_type)] = cid

        conn.executemany(
            """INSERT OR IGNORE INTO tasks
               (id, title, body, assignee, status, max_runtime_seconds,
                tenant, created_at, created_by, workspace_kind,
                workspace_path, consecutive_failures, goal_mode, priority)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            cards
        )
        print(f"  ✓ {len(cards)} cards inserted")

        # ── Pass 2: Insert parent-child links ──
        links = []

        def add_link(parent_key, child_key):
            parent_id = card_ids.get(parent_key)
            child_id = card_ids.get(child_key)
            if parent_id and child_id:
                links.append((parent_id, child_id))

        for ch in chapters:
            num = ch["num"]

            # Inside each chapter: Research → Write → Review
            add_link((num, "research"), (num, "write"))
            add_link((num, "write"), (num, "review"))

            # Cross-chapter: Write(N-1) → Research(N)
            if num > 1:
                add_link((num - 1, "write"), (num, "research"))

            # Cross-chapter: Review(N-1) → Write(N)
            if num > 1:
                add_link((num - 1, "review"), (num, "write"))

        conn.executemany(
            "INSERT OR IGNORE INTO task_links (parent_id, child_id) VALUES (?, ?)",
            links
        )
        print(f"  ✓ {len(links)} parent-child links created")

        # ── Pass 3: Add Upload + README card (depends on last chapter's review) ──
        last_ch = chapters[-1]["num"]
        last_review_id = card_ids.get((last_ch, "review"))

        upload_id = make_card_id(slug, 999, "upload")
        conn.execute(
            """INSERT OR IGNORE INTO tasks
               (id, title, body, assignee, status, max_runtime_seconds,
                tenant, created_at, created_by, workspace_kind,
                workspace_path, consecutive_failures, goal_mode, priority)
               VALUES (?, 'Upload & README', ?, 'writer', 'todo',
                1800, ?, ?, 'runner', 'dir', ?, 0, 0, 0)""",
            (
                upload_id,
                textwrap.dedent(f"""\
                    ## Upload & README
                    Create README.md with study overview, chapter list with descriptions.
                    Upload to GDrive:
                      rclone copy {shq(workspace)} \
                        gdrive:research-study/{shq(slug)}/ -v \
                        --include 'chapters/*.md' --include 'findings/*.md' --include 'README.md'
                """),
                slug, now, workspace
            )
        )
        if last_review_id:
            conn.execute(
                "INSERT OR IGNORE INTO task_links (parent_id, child_id) VALUES (?, ?)",
                (last_review_id, upload_id)
            )
        card_ids[("upload",)] = upload_id

        # ── Pass 4: Add Cleanup Cron card (depends on Upload) ──
        cleanup_id = make_card_id(slug, 999, "cleanup")
        conn.execute(
            """INSERT OR IGNORE INTO tasks
               (id, title, body, assignee, status, max_runtime_seconds,
                tenant, created_at, created_by, workspace_kind,
                workspace_path, consecutive_failures, goal_mode, priority)
               VALUES (?, 'Cleanup Watchdog', ?, 'initiator', 'todo',
                900, ?, ?, 'runner', 'dir', ?, 0, 0, 0)""",
            (
                cleanup_id,
                "Pause the kanban watchdog cron now that the study is complete.",
                slug, now, workspace
            )
        )
        conn.execute(
            "INSERT OR IGNORE INTO task_links (parent_id, child_id) VALUES (?, ?)",
            (upload_id, cleanup_id)
        )
        card_ids[("cleanup",)] = cleanup_id

        conn.commit()
        print(f"  ✓ Upload + Cleanup cards created")

    finally:
        conn.close()

    return card_ids


# ── State File ─────────────────────────────────────────────────────────

def save_state(workspace, slug, chapters, card_ids):
    """Save study-state.json for resumability."""
    state = {
        "slug": slug,
        "topic": chapters[0].get("topic_global", ""),
        "chapter_count": len(chapters),
        "card_count": len(card_ids),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "chapters": chapters,
        "cards": {},
    }

    for key, cid in card_ids.items():
        if len(key) == 2:
            num, ctype = key
            state["cards"][f"{num}_{ctype}"] = {
                "id": cid, "type": ctype, "chapter": num,
            }
        else:
            ctype = key[0]
            state["cards"][ctype] = {
                "id": cid, "type": ctype, "chapter": None,
            }

    # Reverse map: card_id -> info
    state["card_map"] = {v["id"]: k for k, v in state["cards"].items()}

    path = os.path.join(workspace, "study-state.json")
    with open(path, "w") as f:
        json.dump(state, f, indent=2)

    print(f"  ✓ State saved: {path}")
    return path


# ── Watchdog ───────────────────────────────────────────────────────────

def setup_watchdog(slug, workspace, deliver):
    """Create a per-study watchdog wrapper + cron job."""
    # Create watchdog wrapper script
    wrapper_path = os.path.join(SCRIPTS_DIR, f"study-{slug}-watchdog.sh")
    wrapper_content = textwrap.dedent(f"""\
        #!/bin/bash
        # Auto-generated by deep-study-runner.py for study '{slug}'
        # Switches to the correct board and runs the kanban watchdog.

        cd /root

        # Switch to the study board
        hermes kanban boards switch {shq(slug)} >/dev/null 2>&1

        # Pass board slug directly so Python doesn't need slow CLI detection
        export KANBAN_BOARD_SLUG={shq(slug)}

        # Run the kanban watchdog
        exec python3 {shq(WATCHDOG_SOURCE)}
    """)

    with open(wrapper_path, "w") as f:
        f.write(wrapper_content)
    os.chmod(wrapper_path, 0o755)
    print(f"  ✓ Watchdog wrapper: {wrapper_path}")

    # Check if cron already exists for this study
    rc, out, err = run(f"hermes cron list", timeout=10, check=False)
    existing = f"study-{slug}-watchdog" in out

    if existing:
        print(f"  ✓ Watchdog cron already exists (skipping)")
        return

    # Create cron job via hermes CLI
    cron_name = f"study-{slug}-watchdog"
    script_name = f"study-{slug}-watchdog.sh"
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
        description="Initialize a deep study kanban board for any topic."
    )
    parser.add_argument("--topic", required=True, help="Study topic name")
    parser.add_argument(
        "--slug", required=True,
        help="Board slug (URL-safe, e.g. 'comprehensive-web-development')"
    )
    parser.add_argument(
        "--workspace", required=True,
        help="Workspace directory (e.g. /root/research-study/<slug>/)"
    )
    parser.add_argument(
        "--chapters-file", required=True,
        help="JSON file with chapters array. Each entry: {num, topic, focus}"
    )
    parser.add_argument(
        "--deliver", default="local",
        help="Delivery target for watchdog notifications (default: local)"
    )
    args = parser.parse_args()

    print(f"╔══════════════════════════════════════════════╗")
    print(f"║  Deep Study Runner v3                        ║")
    print(f"╚══════════════════════════════════════════════╝")
    print(f"")
    print(f"  Topic:    {args.topic}")
    print(f"  Slug:     {args.slug}")
    print(f"  Workspace:{args.workspace}")
    print(f"  Deliver:  {args.deliver}")

    # Load chapters
    if not os.path.isfile(args.chapters_file):
        eprint(f"ERROR: Chapters file not found: {args.chapters_file}")
        sys.exit(1)

    with open(args.chapters_file) as f:
        chapters = json.load(f)

    if not isinstance(chapters, list) or len(chapters) == 0:
        eprint(f"ERROR: Chapters file must contain a non-empty JSON array")
        sys.exit(1)

    total_cards = len(chapters) * 3 + 2  # +2 for Upload & Cleanup
    print(f"")
    print(f"  Chapters: {len(chapters)}")
    print(f"  Cards:    {total_cards} ({len(chapters)}×3 + Upload + Cleanup)")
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
    card_ids = batch_create_cards(db_path, chapters, args.slug, args.workspace)
    print(f"")

    # ── Step 4: Save state ──
    print(f"📋 Step 4/5: State file")
    save_state(args.workspace, args.slug, chapters, card_ids)
    print(f"")

    # ── Step 5: Watchdog ──
    print(f"📋 Step 5/5: Watchdog setup")
    setup_watchdog(args.slug, args.workspace, args.deliver)
    print(f"")

    # ── Summary ──
    first_card_id = card_ids.get((1, "research"), "?")
    last_card_id = card_ids.get(("cleanup",), "?")

    print(f"╔══════════════════════════════════════════════╗")
    print(f"║  ✅ Study initialized!                       ║")
    print(f"╠══════════════════════════════════════════════╣")
    print(f"║  Topic:   {args.topic:<34s} ║")
    print(f"║  Board:   {args.slug:<34s} ║")
    print(f"║  Cards:   {total_cards:<34d} ║")
    print(f"║  Workspace:                                  ║")
    print(f"║    {args.workspace:<36s} ║")
    print(f"║                                              ║")
    print(f"║  First card: {first_card_id}                    ║")
    print(f"║  Last card:  {last_card_id}                    ║")
    print(f"║  Watchdog: every 20min → {args.deliver:<17s} ║")
    print(f"╚══════════════════════════════════════════════╝")


if __name__ == "__main__":
    main()
