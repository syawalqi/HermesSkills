#!/usr/bin/env python3
"""
verify-condensation.py — Post-condensation integrity check for MEMORY.md.

Reads MEMORY.md, validates § delimiter structure, counts entries, reports usage.
Invoked by Phase 2.5 Step 5 of agent-dreaming-agnostic skill.

Usage:
    python3 /root/.hermes/skills/memory/agent-dreaming-agnostic/scripts/verify-condensation.py

Exit codes:
    0 — healthy (structurally sound, <80% capacity)
    1 — issues found (§ corruption, structural defects)
    2 — file not found

Checks performed:
    - Character count vs config limit (2,200)
    - § delimiter count matches N-1 for N entries
    - No empty segments (adjacent § delimiters)
    - No leading § (would create empty first entry)
    - Capacity threshold (<80% = healthy, 80%+ needs condensation)
"""

import os
import sys

MEMORY_PATH = os.path.expanduser('~/.hermes/memories/MEMORY.md')
MEMORY_LIMIT = 2200  # matches memory_char_limit in config.yaml


def main():
    if not os.path.exists(MEMORY_PATH):
        print(f"MEMORY.md not found at {MEMORY_PATH}")
        sys.exit(2)

    with open(MEMORY_PATH, 'r') as f:
        content = f.read()

    char_count = len(content)
    usage_pct = (char_count / MEMORY_LIMIT) * 100

    # Split on § delimiter — each segment is either an entry or empty
    segments = content.split('§')
    populated_entries = sum(1 for s in segments if s.strip())
    empty_segments = len(segments) - populated_entries
    section_count = content.count('§')
    expected_sections = populated_entries - 1 if populated_entries > 0 else 0
    starts_with_section = content.startswith('§')

    # Report
    print(f"📄 MEMORY.md Verification Report")
    print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print(f"  Characters:    {char_count} / {MEMORY_LIMIT} ({usage_pct:.1f}%)")
    print(f"  Entries:       {populated_entries}")
    print(f"  § delimiters:  {section_count} (expected {expected_sections} for {populated_entries} entries)")
    print(f"  Empty segs:    {empty_segments}")
    print(f"  Starts with §: {'⚠️ YES' if starts_with_section else '✅ NO'}")
    print(f"  Status:        {'✅ HEALTHY' if usage_pct < 80 else '⚠️ NEEDS CONDENSATION'} ({usage_pct:.1f}%)")
    print()

    # Run integrity checks
    issues = []

    if section_count != expected_sections:
        issues.append(
            f"§ delimiter mismatch: {section_count} found, "
            f"{expected_sections} expected ({populated_entries} entries)"
        )

    if starts_with_section:
        issues.append(
            "File starts with § — creates zero-length first entry. "
            "Remove leading '§' and ensure first entry is content."
        )

    if usage_pct >= 80:
        issues.append(
            f"Capacity at {usage_pct:.1f}% — exceeds 80% threshold. "
            "Run Phase 2.5 condensation before Phase 2 promotions."
        )

    # Extra empty segments beyond a possible leading-§ empty
    expected_empty = 1 if starts_with_section else 0
    extra_empties = empty_segments - expected_empty
    if extra_empties > 0:
        issues.append(
            f"Found {extra_empties} extra empty segment(s) — "
            f"check for adjacent or trailing § delimiters."
        )

    # Entry-level listing for traceability
    print("  Entry Breakdown:")
    for i, seg in enumerate(segments):
        if seg.strip():
            lines = seg.strip().split('\n')
            first_line = lines[0][:80]
            extra = len(lines) - 1
            extra_marker = f" +{extra} line{'s' if extra>1 else ''}" if extra else ""
            print(f"    [{i+1:2d}] ({len(seg.strip()):3d}c){extra_marker} {first_line}")
        else:
            print(f"    [{i+1:2d}] (empty)")

    if issues:
        print()
        print(f"  ❌ {len(issues)} Issue(s):")
        for issue in issues:
            print(f"     • {issue}")
        return False

    return True


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
