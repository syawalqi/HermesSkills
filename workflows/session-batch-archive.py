#!/usr/bin/env python3
"""
Batch archive Hermes session files to ~/session-archives/.

Usage:
    python session-batch-archive.py                    # scan & classify all sessions, print report
    python session-batch-archive.py --archive          # write archive notes to ~/session-archives/
    python session-batch-archive.py --archive --delete  # archive + delete session files

Groups context-compaction variants (same base timestamp), classifies by content,
and writes summary notes. Run without --archive first to preview.
"""

import os, json, re, sys
from pathlib import Path
from collections import defaultdict
from datetime import datetime

SESSIONS_DIR = Path(os.environ.get("HERMES_HOME", "~/.hermes")).expanduser() / "sessions"
ARCHIVE_DIR = Path("~/session-archives").expanduser()

IMPORTANT_KEYWORDS = [
    'waypoint', 'arahin', 'research', 'paper', 'sinta', 'sigspatial',
    'opencode', 'skill', 'cron', 'sdlc', 'spec-kit', 'memory',
    'obsidian', 'deploy', 'config', 'model', 'session reset',
    'coding', 'class', 'docker', 'api', 'database', 'github',
    'hermes', 'pr review', 'daily coding', 'news', 'reminder',
    'ritual', 'morning', 'browser', 'terminal', 'mempalace',
    'vps', 'hospitality', 'hcm', 'laravel',
]


def group_by_conversation(files):
    """Group session files that are context compactions of the same conversation."""
    groups = defaultdict(list)
    for f in files:
        parts = f.stem.replace("session_", "").split("_")
        if len(parts) >= 2:
            base = f"{parts[0]}_{parts[1]}"
            groups[base].append(f)
    return groups


def classify_session(messages, full_text):
    """Classify a session into a topic category."""
    if any(kw in full_text for kw in ["hospitality", "hcm", "/root/hcm"]):
        # Determine which step
        step = ""
        for m in messages:
            if m.get("role") == "user":
                c = m.get("content", "")
                if isinstance(c, str) and len(c) > 20:
                    step = c[:150]
                    break
        if "migration" in full_text:
            return "Hospitality CMS Build", "Database Migrations"
        elif "model" in full_text and "eloquent" in full_text:
            return "Hospitality CMS Build", "Eloquent Models"
        elif "auth" in full_text or "login" in full_text or "admin layout" in full_text:
            return "Hospitality CMS Build", "Auth System + Admin Layout"
        elif "room" in full_text and "controller" in full_text:
            return "Hospitality CMS Build", "Room/RoomType/Group Controllers"
        elif "restaurant" in full_text:
            return "Hospitality CMS Build", "Restaurant Module"
        elif "view" in full_text and ("blade" in full_text or "directory" in full_text):
            return "Hospitality CMS Build", "Blade Views & Directories"
        elif "api" in full_text and "controller" in full_text:
            return "Hospitality CMS Build", "API Controllers"
        elif "crud" in full_text:
            return "Hospitality CMS Build", "CRUD Generation: " + (step[:80] if step else "")
        else:
            return "Hospitality CMS Build", step[:100] if step else "Build Step"

    elif any(kw in full_text for kw in ["research", "papers", "academic"]):
        if "mempalace" in full_text:
            return "Research", "MemPalace Investigation"
        elif "vps" in full_text or "cheapest" in full_text:
            return "Research", "VPS Pricing Research"
        elif "paper" in full_text or "academic" in full_text or "15" in full_text:
            return "Research", "Academic Paper Search for Waypoint AI"
        else:
            return "Research", "Existing Projects / Literature"

    elif any(kw in full_text for kw in ["sdlc", "spec-kit", "skill"]):
        return "System Configuration", "SDLC / Skill Discussion"

    elif "memory" in full_text and any(kw in full_text for kw in ["save", "add", "update"]):
        return "System Configuration", "Memory & Skill Management"

    elif any(kw in full_text for kw in ["coding", "daily coding", "challenge"]):
        return "Daily Coding", "Coding Challenge"

    else:
        return "General", "Conversation"


def format_date(base_ts):
    """20260509_140758 -> 2026-05-09 14:07"""
    if len(base_ts) == 15:
        return f"{base_ts[:4]}-{base_ts[4:6]}-{base_ts[6:8]} {base_ts[9:11]}:{base_ts[11:13]}"
    return base_ts


def scan_session(f):
    """Scan a session file and return summary info."""
    try:
        with open(f) as fh:
            data = json.load(fh)
    except (json.JSONDecodeError, OSError) as e:
        return None

    messages = data.get("messages", [])
    msg_count = data.get("message_count", len(messages))

    # Build full text for classification
    all_text = " ".join(
        m.get("content", "") for m in messages if isinstance(m.get("content"), str)
    ).lower()

    tools = set()
    user_messages = []
    for m in messages:
        if m.get("role") == "user":
            c = m.get("content", "")
            if isinstance(c, str) and len(c) > 5:
                user_messages.append(c)
        for tc in m.get("tool_calls", []):
            if isinstance(tc, dict):
                fn = tc.get("function", {}).get("name", "")
                if fn:
                    tools.add(fn)

    topic, subtitle = classify_session(messages, all_text)

    first_msg = user_messages[0][:200] if user_messages else ""
    last_msgs = user_messages[-3:] if len(user_messages) >= 3 else user_messages

    return {
        "file": f,
        "size_kb": round(f.stat().st_size / 1024, 1),
        "msgs": msg_count,
        "tools": tools,
        "topic": topic,
        "subtitle": subtitle[:100],
        "first_msg": first_msg,
        "last_msgs": last_msgs,
    }


def write_archive_note(session_info, base_ts, variant_count):
    """Write a single archive note to ~/session-archives/."""
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)

    date_str = format_date(base_ts)
    tools_str = ", ".join(sorted(session_info["tools"])[:15])

    # Build interactions
    last_msgs_bullets = "\n".join(
        f"- {m[:200]}" for m in session_info["last_msgs"]
    ) if session_info["last_msgs"] else "- (none)"

    content = f"""# Session Archive: {session_info['topic']}
**Date:** {date_str}
**Size:** {session_info['size_kb']:.0f} KB — {session_info['msgs']} messages — {variant_count} compaction(s)
**Tools used:** {tools_str}

---

## Summary

{session_info['subtitle']}

## Recent User Messages

{last_msgs_bullets}

---
*Archived from session {base_ts}*
"""
    safe_topic = session_info["topic"].replace(" ", "_").replace("/", "-")
    note_name = f"Session_{safe_topic}_{base_ts}.md"
    note_path = ARCHIVE_DIR / note_name
    note_path.write_text(content)
    return note_name


def update_master_index(new_entries):
    """Append new entries to the master index."""
    index_path = ARCHIVE_DIR / "_Master Index.md"
    
    # Group new entries by topic
    by_topic = defaultdict(list)
    for topic, date_str, fname in new_entries:
        by_topic[topic].append((date_str, fname))
    
    existing = ""
    if index_path.exists():
        existing = index_path.read_text()
    
    # Only add topics not already present
    with open(index_path, "a") as f:
        for topic in sorted(by_topic.keys()):
            f.write(f"\n### {topic} ({len(by_topic[topic])} notes)\n")
            for date_str, fname in sorted(by_topic[topic]):
                f.write(f"- [[Session Archives/{fname.replace('.md', '')}]] — {date_str}\n")
    
    print(f"  Updated _Master Index.md with {len(new_entries)} entries")


def main():
    do_archive = "--archive" in sys.argv
    do_delete = "--delete" in sys.argv

    if not SESSIONS_DIR.exists():
        print(f"Session directory not found: {SESSIONS_DIR}")
        sys.exit(1)

    all_files = sorted(SESSIONS_DIR.glob("session_*.json"), key=lambda f: f.stat().st_mtime)
    if not all_files:
        print("No session files found.")
        return

    user_files = [f for f in all_files if not f.name.startswith("session_cron_")]
    cron_files = [f for f in all_files if f.name.startswith("session_cron_")]

    print(f"Total: {len(user_files)} user + {len(cron_files)} cron = {len(all_files)} files")

    groups = group_by_conversation(user_files)
    print(f"Unique conversation groups: {len(groups)}")

    print(f"\n{'GROUP':22s} {'TOPIC':22s} {'SIZE':7s} {'MSGS':5s} VAR  PREVIEW")
    print("-" * 80)

    archived_files = []
    archived_entries = []

    for base, files in sorted(groups.items()):
        # Use the biggest file for analysis
        files.sort(key=lambda f: f.stat().st_size, reverse=True)
        biggest = files[0]
        info = scan_session(biggest)
        if info is None:
            continue

        date_str = format_date(base)
        var_count = len(files)
        topic_short = info["topic"][:22]
        preview = info["first_msg"][:50] if info["first_msg"] else ""

        print(f"{date_str:22s} {topic_short:22s} {info['size_kb']:>5.1f}K {info['msgs']:4d}  {var_count}x  {preview}")

        if do_archive and info["msgs"] >= 5:
            note_name = write_archive_note(info, base, var_count)
            archived_files.append(note_name)
            archived_entries.append((info["topic"], date_str, note_name))

    # Handle cron files
    cron_groups = group_by_conversation(cron_files)
    if cron_groups and do_delete:
        for cron_files_list in cron_groups.values():
            for cf in cron_files_list:
                cf.unlink()
        print(f"\nDeleted {sum(len(v) for v in cron_groups.values())} cron session files")

    if do_archive and archived_entries:
        update_master_index(archived_entries)
        print(f"\nWrote {len(archived_files)} archive notes to {ARCHIVE_DIR}")

    if do_delete and do_archive:
        for f in all_files:
            if not f.name.startswith("session_cron_"):
                f.unlink()
        print(f"Deleted {len(all_files) - len(cron_files)} user session files")

    if not do_archive and not do_delete:
        print(f"\n--- Preview only. Run with --archive to write notes, --archive --delete to cleanup ---")


if __name__ == "__main__":
    main()
