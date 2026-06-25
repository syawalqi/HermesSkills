#!/usr/bin/env python3
"""Kanban watchdog — polls every N min, reports progress, self-heals common issues."""
import sqlite3, os, json, subprocess, time, re
from datetime import datetime

STATE_FILE = os.path.expanduser("~/.hermes/kanban-watchdog-state.json")
BOARDS_DIR = os.path.expanduser("~/.hermes/kanban/boards")

def get_active_board_db():
    """Detect the active (current) board's kanban.db path.
    Checks KANBAN_BOARD_SLUG env var first (fast path from shell wrapper),
    falls back to 'hermes kanban boards list' (slow CLI)."""
    # Fast path: env var from shell wrapper
    slug = os.environ.get('KANBAN_BOARD_SLUG', '')
    if slug:
        db_path = os.path.join(BOARDS_DIR, slug, 'kanban.db')
        if os.path.exists(db_path):
            return db_path, slug
    # Slow path: parse CLI output
    try:
        r = subprocess.run(['hermes', 'kanban', 'boards', 'list'],
                           capture_output=True, text=True, timeout=15)
        for line in r.stdout.splitlines():
            # Lines marked with ● are the active board
            if line.strip().startswith('●'):
                parts = line.split()
                # slug is the second column after the bullet
                for i, p in enumerate(parts):
                    if p.startswith('●') and i+1 < len(parts):
                        slug = parts[i+1].strip()
                        db_path = os.path.join(BOARDS_DIR, slug, 'kanban.db')
                        if os.path.exists(db_path):
                            return db_path, slug
        # Fallback: default board
        default_db = os.path.expanduser("~/.hermes/kanban.db")
        if os.path.exists(default_db):
            return default_db, "default"
    except:
        pass
    return os.path.expanduser("~/.hermes/kanban.db"), "default"

def get_status():
    DB, BOARD_SLUG = get_active_board_db()
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cur = conn.execute("SELECT status, COUNT(*) FROM tasks WHERE status IN ('done','running','blocked','todo','ready','processing') GROUP BY status")
    counts = {r[0]: r[1] for r in cur.fetchall()}
    cur2 = conn.execute("""SELECT t.id, t.title, t.consecutive_failures, e.payload FROM tasks t
        JOIN task_events e ON e.task_id = t.id
        WHERE t.status='blocked' AND e.kind='blocked'
        AND e.id=(SELECT MAX(id) FROM task_events WHERE task_id=t.id AND kind='blocked')
        ORDER BY t.title""")
    blocked = []
    for r in cur2.fetchall():
        reason = ""
        try: p = json.loads(r['payload'] or '{}'); reason = p.get('reason','')
        except: pass
        blocked.append({'id':r['id'],'title':r['title'],'reason':reason[:200],'failures':r['consecutive_failures']})
    cur3 = conn.execute("SELECT COUNT(*) FROM tasks WHERE status NOT IN ('archived')")
    total = cur3.fetchone()[0]
    conn.close()
    return counts, blocked, total

def run(args):
    try:
        env = os.environ.copy()
        ef = os.path.expanduser("~/.hermes/.env")
        if os.path.exists(ef):
            with open(ef) as f:
                for line in f:
                    l = line.strip()
                    if l and not l.startswith('#') and '=' in l:
                        k, v = l.split('=', 1); env[k] = v
        r = subprocess.run(['hermes']+args.split(), capture_output=True, text=True, timeout=30, env=env)
        return r.returncode==0, (r.stdout or r.stderr).strip()
    except: return False, "error"

def auto_heal(card):
    """Try to fix any newly blocked card with one reassign attempt.
    Specific patterns first, then catch-all for everything else.
    If card re-blocks after heal, it goes to known_blocked and alerts user."""
    rid = card['id']; reason = card['reason'].lower()
    prof = "researcher" if "research" in card['title'].lower() else "writer" if "write" in card['title'].lower() else "reviewer"

    # File-not-found: verify file exists before reassigning reviewer
    if 'file' in reason and ('not exist' in reason or 'not found' in reason):
        m = re.search(r'Ch(\d+)', card['title'])
        if m:
            wsp = card.get('workspace', '/root/research-study')
            if os.path.exists(wsp):
                for f in os.listdir(wsp):
                    if f.startswith(f"ch{m.group(1)}") and f.endswith('.md'):
                        ok, _ = run(f"kanban reassign --reclaim --reason 'Auto-fix: file exists' {rid} reviewer")
                        if ok: return True

    # Catch-all: try reassign on ANY new block (timeout, rate limit, missing tools,
    # iteration budget, connection errors, server errors, DB locked, etc.)
    # If it re-blocks, known_blocked prevents infinite retries — user gets alerted.
    ok, _ = run(f"kanban reassign --reclaim --reason 'Auto-fix: retry' {rid} {prof}")
    return ok

def is_sleep(): h = datetime.now().hour; return h >= 23 or h < 7

def cleanup_zombies(DB):
    """Kill orphaned researcher/writer/reviewer processes whose card was re-spawned.
    
    When the gateway times out a card and spawns a replacement, the original
    process keeps running — wasting RAM and duplicating work. This finds those
    zombies and SIGTERMs them."""
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    running = conn.execute(
        "SELECT id, title FROM tasks WHERE status='running'"
    ).fetchall()
    kills = []
    for card in running:
        spawned = conn.execute(
            "SELECT payload, id FROM task_events WHERE task_id=? AND kind='spawned' ORDER BY id DESC",
            (card['id'],)
        ).fetchall()
        if len(spawned) <= 1:
            continue  # only one spawn — no zombie possible
        # Latest spawn = current active worker
        current_pid = None
        try: current_pid = json.loads(spawned[0]['payload']).get('pid')
        except: pass
        if not current_pid:
            continue
        # Check older spawns — are they still alive?
        for event in spawned[1:]:
            try:
                pid = json.loads(event['payload']).get('pid')
                if not pid or pid == current_pid:
                    continue
                # Check if PID is still running (match Hermes researcher/writer/reviewer)
                r = subprocess.run(
                    ['ps', '-p', str(pid), '-o', 'comm='],
                    capture_output=True, text=True, timeout=5
                )
                if r.returncode == 0 and 'python' in (r.stdout or '').lower():
                    os.kill(pid, 15)  # SIGTERM first
                    time.sleep(1)
                    try:
                        os.kill(pid, 0)  # still alive?
                        os.kill(pid, 9)  # SIGKILL
                    except OSError:
                        pass  # already dead
                    kills.append({'pid': pid, 'card': card['title'][:60]})
            except (json.JSONDecodeError, OSError, subprocess.TimeoutExpired):
                pass
    conn.close()
    return kills

def main():
    counts, blocked, total = get_status()
    DB, _ = get_active_board_db()
    zombies = cleanup_zombies(DB)
    prev = {}
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f: prev = json.load(f)
    done = counts.get('done',0); running = counts.get('running',0)
    # Self-destruct removed: cleanup card handles this.
    # See deep-study: README+Upload → Cleanup Watchdog chain.
    if done == total and total > 0:
        print(f"📦 Watchdog: All {total} cards complete. Cleanup card handles removal.")
        return
    healed = []; stuck = []
    for card in blocked:
        if card['id'] not in prev.get('known_blocked',[]) and auto_heal(card):
            healed.append(card['id']); time.sleep(2); continue
        stuck.append(card)
    pct = int(done/total*100) if total>0 else 0
    bar = '█'*(pct//10)+'░'*(10-pct//10)
    lines = []
    if is_sleep():
        if stuck:
            for b in stuck: lines.append(f"🚨 **{b['title'][:60]}** stuck\\n└ {b['reason'][:120]}")
        if healed: lines.append(f"🔧 Auto-healed {len(healed)} overnight")
        if zombies: lines.append(f"💀 Killed {len(zombies)} zombie process(es)")
        if not lines: return
    else:
        parts = [f"📊 **Kanban** `{bar}` **{done}/{total}**"]
        if running: parts.append(f"🔄 {running}")
        if healed: parts.append(f"🔧 +{len(healed)} auto-fixed")
        if zombies: parts.append(f"💀 +{len(zombies)} zombie-killed")
        if stuck: parts.append(f"🔴 {len(stuck)} stuck")
        if done > prev.get('last_done',0): parts.append(f"✅ +{done-prev.get('last_done',0)}")
        if len(parts)>1 or stuck:
            lines.insert(0,' · '.join(parts))
            for b in stuck: lines.append(f"🔴 {b['title'][:50]} — {b['reason'][:100]}")
    if lines: print('\n'.join(lines))
    prev['known_blocked'] = list(set([b['id'] for b in stuck]+prev.get('known_blocked',[])))
    prev['last_done'] = done
    with open(STATE_FILE,'w') as f: json.dump(prev, f)

if __name__=='__main__': main()
