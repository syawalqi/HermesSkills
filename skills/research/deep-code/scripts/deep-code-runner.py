#!/usr/bin/env python3
"""
Deep Code Runner — deterministic kanban initializer for building full-stack apps.

Usage:
  python3 deep-code-runner.py \\
    --project "Task Manager App" \\
    --stack "Laravel" \\
    --slug task-manager \\
    --workspace /root/build-app/task-manager/ \\
    --features-file /root/build-app/task-manager/features.json \\
    --deliver telegram:5306821896

Part of the deep-code skill. Creates a kanban board with cards for:
  - Architecture research → review
  - Per-feature: research → implement → review
  - Compiler → Deploy → Cleanup

Each "implement" card writes REAL CODE FILES to the project's app/ directory.
"""

import argparse
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import textwrap
from datetime import datetime, timezone


HERMES_HOME = os.path.expanduser("~/.hermes")
SCRIPTS_DIR = os.path.join(HERMES_HOME, "scripts")
WATCHDOG_SOURCE = os.path.join(
    HERMES_HOME, "skills", "research", "deep-code", "scripts", "kanban-watchdog.py"
)

PROFILES = ["researcher", "writer", "reviewer"]

DEFAULT_RUNTIME_SEC = {
    "arch-research": 3600,
    "fea-research": 1800,
    "implement": 3600,
    "review": 1200,
    "compiler": 3600,
    "deploy": 900,
    "cleanup": 900,
}

# Feature types in order (after architecture)
FEATURE_ORDER = []


def eprint(*args, **kwargs):
    print(*args, file=sys.stderr, **kwargs)


def shq(s):
    return "'" + s.replace("'", "'\\''") + "'"


def run(cmd, timeout=30, check=True):
    result = subprocess.run(
        cmd, shell=True, capture_output=True, text=True, timeout=timeout
    )
    if check and result.returncode != 0:
        eprint(f"ERROR: {cmd}")
        eprint(result.stderr.strip())
        sys.exit(1)
    return result.returncode, result.stdout.strip(), result.stderr.strip()


def make_card_id(slug, num, card_type):
    raw = f"code:{slug}:f{num:02d}:{card_type}"
    h = hashlib.md5(raw.encode()).hexdigest()[:8]
    return f"t_{h}"


# ── Card Body Generators ──

def arch_research_body(project, stack, focus):
    return textwrap.dedent(f"""\
        ## Architecture Research: {project}

        **Stack:** {stack}
        **Focus:** {focus}

        Research and design the system architecture. Decompose into sub-topics:
        - {stack} conventions and best practices
        - Database schema design
        - Package/library choices
        - Security patterns
        - API/route design

        Delegate via delegate_task(tasks=[]), then consolidate into:
        `findings/architecture.md`

        ⚠ Use batch delegate_task — do NOT use background=True.
    """)


def arch_review_body():
    return textwrap.dedent(f"""\
        ## Architecture Review

        Quality gate for system architecture.

        1. Check `findings/architecture.md` — concrete decisions, not vague
        2. Database schema is defined
        3. Security patterns identified
        4. Folder structure matches {stack} conventions
        Pass/Fail with specific evidence.
    """)


def fea_research_body(num, section, type_, focus):
    return textwrap.dedent(f"""\
        ## Feature {num} Research: {section}

        **Type:** {type_}
        **Focus:** {focus}

        This is feature-specific research.

        1. Read `findings/architecture.md` for the blueprint
        2. Read existing code in `app/` to understand current state
        3. Search for {type_}-specific docs, examples, and best practices
        4. Write findings to `findings/fea-{type_}.md`

        ⚠ Use batch delegate_task — do NOT use background=True.
    """)


def implement_body(num, section, type_, stack, workspace):
    ws = workspace.rstrip("/") + "/"
    return textwrap.dedent(f"""\
        ## Feature {num} Implement: {section}

        **Type:** {type_}
        **Stack:** {stack}

        Read findings:
        - `findings/architecture.md` — must follow this blueprint
        - `findings/fea-{type_}.md` — feature-specific research
        - Code in `{ws}app/` — see what's already built

        Write ACTUAL CODE FILES in `{ws}app/`:
        - Models, migrations, controllers (backend)
        - Routes, middleware (config)
        - Views, components (frontend)
        - Tests

        ⚠ Write real source files, not markdown. Follow project conventions.
    """)


def review_body(num, section, type_):
    return textwrap.dedent(f"""\
        ## Feature {num} Review: {section}

        Code review for {type_} feature.

        1. Read `findings/architecture.md` — does code follow it?
        2. Read the actual code files in `app/`
        3. Check: functionality, security, code quality, tests
        4. Try running tests and `php artisan route:list` if applicable
        Pass/Fail with specific evidence.
    """)


def compiler_body(project, workspace):
    ws = workspace.rstrip("/") + "/"
    return textwrap.dedent(f"""\
        ## Phase 3: Compiler — Verify & Finalize

        Project: {project}

        1. Verify ALL features are present in `{ws}app/`
        2. Run full test suite:
           ```bash
           cd {ws}app && php artisan test 2>&1 || python -m pytest 2>&1 || npm test 2>&1
           ```
        3. Fix any integration issues between features
        4. Create `{ws}app/README.md` with project overview
        5. Run a final syntax/lint check

        ⚠ This is integration and verification — don't add new features.
    """)


# ── Validation ──

def validate_profiles():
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
        sys.exit(1)
    print("  ✓ Profiles: researcher, writer, reviewer configured")


def validate_workspace(workspace):
    for subdir in ["research", "findings"]:
        os.makedirs(os.path.join(workspace, subdir), exist_ok=True)
    app_dir = os.path.join(workspace, "app")
    if not os.path.isdir(app_dir):
        print(f"  ⚠  No app/ directory at {app_dir}")
        print("     Scaffold the project before running:")
        print(f"     composer create-project laravel/laravel {app_dir}")
        print(f"     laravel new {app_dir}")
    print(f"  ✓ Workspace: {workspace}")


# ── Board Operations ──

def create_board(slug):
    board_dir = os.path.join(HERMES_HOME, "kanban", "boards", slug)
    db_path = os.path.join(board_dir, "kanban.db")
    if os.path.exists(db_path):
        print(f"  ✓ Board '{slug}' already exists (reusing)")
        return db_path
    rc, out, err = run(f"hermes kanban boards create {shq(slug)}", timeout=15)
    if not os.path.exists(db_path):
        eprint(f"ERROR: Board creation failed — {db_path} not found")
        sys.exit(1)
    print(f"  ✓ Board '{slug}' created")
    return db_path


# ── Card Creation ──

def batch_create_cards(db_path, features, slug, workspace, stack):
    card_ids = {}
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=OFF")

    try:
        now = int(time.time())
        cards = []

        # --- Feature 0: Architecture (research + review only) ---
        aid = make_card_id(slug, 0, "research")
        card_ids[(0, "research")] = aid
        cards.append((
            aid,
            "Architecture Research",
            arch_research_body(
                features[0].get("topic", slug),
                stack,
                features[0].get("focus", "")
            ),
            "researcher",
            "ready",
            DEFAULT_RUNTIME_SEC["arch-research"],
            slug, now, "runner", "dir", workspace, 0, 0, 0
        ))

        a_rev = make_card_id(slug, 0, "review")
        card_ids[(0, "review")] = a_rev
        cards.append((
            a_rev,
            "Architecture Review",
            arch_review_body(),
            "reviewer",
            "todo",
            DEFAULT_RUNTIME_SEC["review"],
            slug, now, "runner", "dir", workspace, 0, 0, 0
        ))

        # --- Features 1+ : research → implement → review ---
        for feat in features:
            num = feat["num"]
            section = feat["section"]
            type_ = feat.get("type", f"fea-{num}")
            focus = feat.get("focus", "")

            if num == 0:
                continue  # Already handled

            # Research card
            rid = make_card_id(slug, num, "research")
            card_ids[(num, "research")] = rid
            cards.append((
                rid,
                f"F{num:02d} Research: {section}",
                fea_research_body(num, section, type_, focus),
                "researcher",
                "todo",
                DEFAULT_RUNTIME_SEC["fea-research"],
                slug, now, "runner", "dir", workspace, 0, 0, 0
            ))

            # Implement card
            iid = make_card_id(slug, num, "implement")
            card_ids[(num, "implement")] = iid
            cards.append((
                iid,
                f"F{num:02d} Implement: {section}",
                implement_body(num, section, type_, stack, workspace),
                "writer",
                "todo",
                DEFAULT_RUNTIME_SEC["implement"],
                slug, now, "runner", "dir", workspace, 0, 0, 0
            ))

            # Review card
            revid = make_card_id(slug, num, "review")
            card_ids[(num, "review")] = revid
            cards.append((
                revid,
                f"F{num:02d} Review: {section}",
                review_body(num, section, type_),
                "reviewer",
                "todo",
                DEFAULT_RUNTIME_SEC["review"],
                slug, now, "runner", "dir", workspace, 0, 0, 0
            ))

        # --- Compiler ---
        last_fea = max(f["num"] for f in features if f["num"] > 0)
        cid = make_card_id(slug, 999, "compiler")
        card_ids[(999, "compiler")] = cid
        cards.append((
            cid,
            "Compiler: Verify & Finalize",
            compiler_body(features[0].get("topic", slug), workspace),
            "writer",
            "todo",
            DEFAULT_RUNTIME_SEC["compiler"],
            slug, now, "runner", "dir", workspace, 0, 0, 0
        ))

        # --- Deploy ---
        did = make_card_id(slug, 999, "deploy")
        card_ids[(999, "deploy")] = did
        cards.append((
            did,
            "Deploy & README",
            "Create deployment script or instructions.\nUpload to GDrive or push to GitHub.",  # noqa: E501
            "writer",
            "todo",
            DEFAULT_RUNTIME_SEC["deploy"],
            slug, now, "runner", "dir", workspace, 0, 0, 0
        ))

        # --- Cleanup ---
        cleanid = make_card_id(slug, 999, "cleanup")
        card_ids[(999, "cleanup")] = cleanid
        cards.append((
            cleanid,
            "Cleanup Watchdog",
            "Pause the kanban watchdog cron now that the app is complete.",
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

        # ── Pass 2: Parent-child links ──
        links = []

        def add_link(pk, ck):
            p = card_ids.get(pk)
            c = card_ids.get(ck)
            if p and c:
                links.append((p, c))

        # Architecture: research → review
        add_link((0, "research"), (0, "review"))

        # Architecture review → first feature research
        fea_nums = sorted([f["num"] for f in features if f["num"] > 0])
        if fea_nums:
            add_link((0, "review"), (fea_nums[0], "research"))

        # Per-feature internal + cross links
        for i, num in enumerate(fea_nums):
            # Internal: research → implement → review
            add_link((num, "research"), (num, "implement"))
            add_link((num, "implement"), (num, "review"))

            # Cross: review(N-1) → research(N) and implement(N)
            if i == 0:
                # First feature also needs architecture review for implement
                add_link((0, "review"), (num, "implement"))
            else:
                prev_num = fea_nums[i - 1]
                add_link((prev_num, "review"), (num, "research"))
                add_link((prev_num, "review"), (num, "implement"))

        # Last feature review → compiler → deploy → cleanup
        if fea_nums:
            add_link((fea_nums[-1], "review"), (999, "compiler"))
        add_link((999, "compiler"), (999, "deploy"))
        add_link((999, "deploy"), (999, "cleanup"))

        conn.executemany(
            "INSERT OR IGNORE INTO task_links (parent_id, child_id) VALUES (?, ?)",
            links
        )
        print(f"  ✓ {len(links)} parent-child links created")
        conn.commit()

    finally:
        conn.close()
    return card_ids


# ── State File ──

def save_state(workspace, slug, features, card_ids):
    state = {
        "slug": slug,
        "project": features[0].get("topic", "") if features else "",
        "feature_count": len(features),
        "card_count": len(card_ids),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "features": features,
        "cards": {},
    }
    for key, cid in card_ids.items():
        if len(key) == 2:
            num, ctype = key
            state["cards"][f"{num}_{ctype}"] = {"id": cid, "type": ctype, "feature": num}
        else:
            state["cards"][key[0]] = {"id": cid, "type": key[0], "feature": None}
    state["card_map"] = {v["id"]: k for k, v in state["cards"].items()}
    path = os.path.join(workspace, "study-state.json")
    with open(path, "w") as f:
        json.dump(state, f, indent=2)
    print(f"  ✓ State saved: {path}")


# ── Watchdog ──

def setup_watchdog(slug, deliver):
    wrapper_path = os.path.join(SCRIPTS_DIR, f"code-{slug}-watchdog.sh")
    wrapper_content = textwrap.dedent(f"""\
        #!/bin/bash
        cd /root
        hermes kanban boards switch {shq(slug)} >/dev/null 2>&1
        export KANBAN_BOARD_SLUG={shq(slug)}
        exec python3 {shq(WATCHDOG_SOURCE)}
    """)
    with open(wrapper_path, "w") as f:
        f.write(wrapper_content)
    os.chmod(wrapper_path, 0o755)
    print(f"  ✓ Watchdog wrapper: {wrapper_path}")

    rc, out, _ = run(f"hermes cron list", timeout=10, check=False)
    existing = f"code-{slug}-watchdog" in out
    if existing:
        print(f"  ✓ Watchdog cron already exists (skipping)")
        return

    cron_name = f"code-{slug}-watchdog"
    script_name = f"code-{slug}-watchdog.sh"
    rc, out, err = run(
        f"hermes cron create "
        f"--name {shq(cron_name)} "
        f"--script {shq(script_name)} "
        f"--deliver {shq(deliver)} "
        f"--no-agent "
        f"{shq('*/20 * * * *')}",
        timeout=15, check=False
    )
    if rc == 0:
        print(f"  ✓ Watchdog cron created: every 20min → {deliver}")
    else:
        print(f"  ⚠  Cron creation had issues (rc={rc})")


# ── Main ──

def main():
    parser = argparse.ArgumentParser(
        description="Initialize a deep code kanban board for any application."
    )
    parser.add_argument("--project", required=True, help="Project name")
    parser.add_argument("--stack", default="Laravel", help="Tech stack (Laravel, Flask, etc.)")
    parser.add_argument("--slug", required=True, help="Board slug")
    parser.add_argument("--workspace", required=True, help="Workspace directory")
    parser.add_argument("--features-file", required=True, help="JSON features file")
    parser.add_argument("--deliver", default="local", help="Delivery target")
    args = parser.parse_args()

    print(f"╔══════════════════════════════════════════════╗")
    print(f"║  Deep Code Runner v1.0                       ║")
    print(f"╚══════════════════════════════════════════════╝")
    print(f"  Project:   {args.project}")
    print(f"  Stack:     {args.stack}")
    print(f"  Slug:      {args.slug}")
    print(f"  Workspace: {args.workspace}")
    print(f"  Deliver:   {args.deliver}")

    if not os.path.isfile(args.features_file):
        eprint(f"ERROR: Features file not found: {args.features_file}")
        sys.exit(1)
    with open(args.features_file) as f:
        features = json.load(f)
    if not isinstance(features, list) or len(features) < 2:
        eprint("ERROR: Features file must have at least 2 entries (architecture + 1 feature)")
        sys.exit(1)
    if features[0].get("type", "") != "architecture":
        eprint("ERROR: First feature must have type='architecture'")
        sys.exit(1)

    fea_count = len([f for f in features if f["num"] > 0])
    total_cards = 2 + fea_count * 3 + 3  # arch + fea*3 + compiler + deploy + cleanup
    print(f"  Features: {fea_count} + architecture")
    print(f"  Cards:    {total_cards}")
    print()

    print("📋 Step 1/5: Validation")
    validate_profiles()
    validate_workspace(args.workspace)
    print()

    print("📋 Step 2/5: Board creation")
    db_path = create_board(args.slug)
    print()

    print("📋 Step 3/5: Card creation")
    card_ids = batch_create_cards(db_path, features, args.slug, args.workspace, args.stack)
    print()

    print("📋 Step 4/5: State file")
    save_state(args.workspace, args.slug, features, card_ids)
    print()

    print("📋 Step 5/5: Watchdog setup")
    setup_watchdog(args.slug, args.deliver)
    print()

    print(f"╔══════════════════════════════════════════════╗")
    print(f"║  ✅ App build initialized!                   ║")
    print(f"╠══════════════════════════════════════════════╣")
    print(f"║  Project: {args.project:<36s} ║")
    print(f"║  Board:   {args.slug:<36s} ║")
    print(f"║  Cards:   {total_cards:<36d} ║")
    print(f"║  Pipeline:                                   ║")
    print(f"║    Phase 1: Architecture → Review             ║")
    print(f"║    Phase 2: {fea_count} features × research→impl→review  ║")
    print(f"║    Phase 3: Compiler → Deploy → Cleanup       ║")
    print(f"║  Watchdog: every 20min → {args.deliver:<17s} ║")
    print(f"╚══════════════════════════════════════════════╝")


if __name__ == "__main__":
    main()
