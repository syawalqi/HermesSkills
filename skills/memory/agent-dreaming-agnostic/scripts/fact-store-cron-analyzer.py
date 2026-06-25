#!/usr/bin/env python3
"""
fact-store-cron-analyzer.py — Read-only holographic fact_store analysis for cron Dreaming cycles.

Usage:
    python3 scripts/fact-store-cron-analyzer.py

Run this from Phase 2.5 (cron fallback) when fact_store tools are unavailable.
Provides: trust distribution, retrieval stats, auto-extract junk detection,
content overlap pairs, HRR vector coverage, credential/sensitive data scan.

Relies on $HERMES_HOME/memory_store.db which defaults to /root/.hermes/memory_store.db.
"""

import sqlite3
import time
from datetime import datetime

DB_PATH = '/root/.hermes/memory_store.db'


def analyze():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row

    rows = db.execute('''
        SELECT fact_id, content, category, tags, trust_score,
               retrieval_count, helpful_count, created_at
        FROM facts ORDER BY created_at DESC
    ''').fetchall()

    now_ts = time.time()
    total = len(rows)
    print(f"=== FACT STORE ANALYSIS ({total} total facts) ===")
    print()

    # --- Trust distribution ---
    trust_dist = {}
    retrieval_zero = 0
    retrieval_zero_old = 0
    auto_extract_like = 0

    for r in rows:
        ts_raw = r['created_at']
        age_days = _age_days(ts_raw, now_ts)

        t = r['trust_score']
        trust_dist[t] = trust_dist.get(t, 0) + 1

        if r['retrieval_count'] == 0:
            retrieval_zero += 1
            if age_days > 7:
                retrieval_zero_old += 1

        tags = r['tags']
        if _is_auto_extract(tags, r['category']):
            auto_extract_like += 1

    print("Trust Score Distribution:")
    for t in sorted(trust_dist.keys(), reverse=True):
        print(f"  trust={t}: {trust_dist[t]} facts")

    print(f"\nRetrieval: {retrieval_zero}/{total} never retrieved"
          f" ({retrieval_zero / total * 100:.0f}%)")
    print(f"  Of those, {retrieval_zero_old} are >7 days old (decay candidates)")
    print(f"  Auto-extract signals: {auto_extract_like}/{total}"
          f" ({auto_extract_like / total * 100:.0f}%)")

    # --- Auto-extract junk candidates ---
    print("\n=== AUTO-EXTRACT JUNK (no tags, cat=user_pref) ===")
    junk_count = 0
    for r in rows:
        if _is_auto_extract(r['tags'], r['category']):
            junk_count += 1
            ad = _age_days(r['created_at'], now_ts)
            print(f"  #{r['fact_id']} trust={r['trust_score']} age={ad:.0f}d"
                  f" ret={r['retrieval_count']} {r['content'][:90]}")
    print(f"\nTotal junk: {junk_count}/{total} ({junk_count / total * 100:.0f}%)")
    if junk_count / max(total, 1) > 0.25:
        print("  ⚠ ABOVE 25% THRESHOLD — disable auto_extract in config.yaml")

    # --- Content overlap ---
    print("\n=== CONTENT OVERLAP PAIRS (word overlap >40%) ===")
    found = 0
    for i, r1 in enumerate(rows):
        for j, r2 in enumerate(rows):
            if i >= j:
                continue
            w1 = set(r1['content'].lower().split()[:20])
            w2 = set(r2['content'].lower().split()[:20])
            if len(w1) < 3 or len(w2) < 3:
                continue
            union = len(w1 | w2)
            if union == 0:
                continue
            overlap = len(w1 & w2) / union
            if overlap > 0.4:
                found += 1
                print(f"  #{r1['fact_id']} <-> #{r2['fact_id']} ({overlap:.0%})")
                print(f"    #{r1['fact_id']}: {r1['content'][:80]}")
                print(f"    #{r2['fact_id']}: {r2['content'][:80]}")
    if found == 0:
        print("  (none)")

    # --- HRR vector coverage ---
    has = db.execute(
        'SELECT COUNT(*) FROM facts WHERE hrr_vector IS NOT NULL'
        ' AND length(hrr_vector) > 10'
    ).fetchone()[0]
    miss = db.execute(
        'SELECT COUNT(*) FROM facts WHERE hrr_vector IS NULL'
        ' OR length(hrr_vector) <= 10'
    ).fetchone()[0]
    print(f"\n=== HRR Vector Coverage ===")
    print(f"  With HRR: {has}/{total}")
    if miss:
        print(f"  Without: {miss}/{total}  ⚠ orphans (invisible to probe/reason)")

    # --- Credential / sensitive data scan ---
    print(f"\n=== SENSITIVE / CREDENTIAL SCAN ===\n")
    sensitive_patterns = [
        'api_key', 'apikey', 'api-key',
        'password', 'passwd', 'pwd',
        'token', 'secret', 'auth',
        'OPENCODE', 'OPENAI_KEY', 'ANTHROPIC_KEY',
    ]
    sensitive_found = 0
    for r in rows:
        content_lower = (r['content'] or '').lower()
        matched = [pat for pat in sensitive_patterns if pat in content_lower]
        if matched:
            sensitive_found += 1
            print(f"  SENSITIVE #{r['fact_id']} cat={r['category']} trust={r['trust_score']}")
            print(f"    matches: {', '.join(matched)}")
            print(f"    content: {r['content'][:100]}")
            if '=' in r['content'] or ':' in r['content']:
                print(f"    ⚠ CONTAINS '=' or ':' — possible credential exposure")
    if sensitive_found:
        print(f"\n  {sensitive_found} sensitive/credential matches found.")
        print("  Recommend manual removal via `fact_store(action='remove', fact_id=<id>)`")
    else:
        print("  (none found)")

    db.close()


def _age_days(ts_raw, now_ts):
    if ts_raw is None:
        return 999
    if isinstance(ts_raw, (int, float)):
        return (now_ts - ts_raw) / 86400
    if isinstance(ts_raw, str):
        try:
            dt = datetime.fromisoformat(ts_raw)
            return (now_ts - dt.timestamp()) / 86400
        except (ValueError, TypeError):
            return 999
    return 999


def _is_auto_extract(tags, category):
    if tags is None or tags in ('', '[]'):
        return category == 'user_pref'
    return False


if __name__ == '__main__':
    analyze()
