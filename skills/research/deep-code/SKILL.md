---
name: deep-code
title: Deep Code Pipeline
description: "Full-stack app builder — architecture research, per-feature implementation, code review, final assembly. Kanban + parallel subagents."
category: research
version: 1.0.0
tags: [deep-code, development, coding, kanban, subagent, parallel]
---

# Deep Code Pipeline

**Architecture:** Three-phase kanban pipeline for building full-stack applications.

```
PHASE 1 ──── System Architecture Research (1 architect card + review)
                │
PHASE 2 ──── Per-feature serial chain (each: research → implement → review)
  Feature 1:   Database & Models
  Feature 2:   Authentication
  Feature 3:   Core CRUD
  Feature 4:   API Endpoints
  Feature 5:   Frontend UI
  Feature 6:   Testing …and so on
                │
PHASE 3 ──── Compiler: verify integration, run tests, create README, deploy
```

**Single-app only:** One active board at a time. Starting a second app on the same board abandons the first.

**How it's different from deep-paper:** Instead of writing sections of a paper, each "writer" card writes ACTUAL CODE FILES (.php, .js, .blade.php) in the project directory. The code builds up incrementally on disk as each feature is implemented and reviewed.

---

## Phase 0: Scope

Define the application's stack and features. Present to user for approval. If user says "just go," proceed to Phase 1.

### Pre-Flight Checklist

1. **Existing boards** — `hermes kanban boards list`. If a board with the same slug exists, confirm before deleting.
2. **Leftover watchdog crons** — `hermes cron list | grep code-`. Remove if stale: `cronjob remove <id>`.
3. **Leftover project** — Check `/root/build-app/{App-Slug}/`. Confirm before wiping.
4. **Profiles** — `researcher`, `writer`, `reviewer` must exist with full config (see Worker Profiles).
5. **Stack** — Confirm the stack (Laravel, Flask, etc.) and whether to scaffold the project before running the pipeline.

---

## Phase 1: Initiate (Automated Runner)

**Your job stops after generating features.json and running the script.**

### Step 1: Generate features.json
```bash
cat > /root/build-app/{App-Slug}/features.json << 'EOF'
[
  {"num": 0, "section": "System Architecture", "type": "architecture", "focus": "Design overall architecture, stack decisions, DB schema"},
  {"num": 1, "section": "Database & Models", "type": "database", "focus": "Migrations, models, relationships, seeders"},
  {"num": 2, "section": "Authentication", "type": "auth", "focus": "Login, register, password reset, middleware"},
  {"num": 3, "section": "Core CRUD", "type": "crud", "focus": "CRUD operations for main entity"},
  {"num": 4, "section": "API Endpoints", "type": "api", "focus": "RESTful routes, controllers, validation"},
  {"num": 5, "section": "Frontend UI", "type": "ui", "focus": "Views, components, Tailwind styling"},
  {"num": 6, "section": "Testing", "type": "testing", "focus": "Feature tests, unit tests, browser tests"}
]
EOF
```

### Step 2: Run the runner script
```bash
python3 /root/.hermes/skills/research/deep-code/scripts/deep-code-runner.py \
  --project "Project Name" \
  --stack "Laravel" \
  --slug {App-Slug} \
  --workspace /root/build-app/{App-Slug}/ \
  --features-file /root/build-app/{App-Slug}/features.json \
  --deliver telegram:5306821896
```

Optionally, scaffold the project first:
```bash
composer create-project laravel/laravel /root/build-app/{App-Slug}/app
```

### Step 3: Step back

The kanban dispatcher polls every 60s and spawns profiles as cards become `ready`. Each "implement" card writes actual code to `app/` directory. Code accumulates incrementally.

---

## Phase 2: Core Workflow

### Card Chain

```
Architecture Research ──► Architecture Review
                                │
                         ╔══════════════════════════╗
                         ║  PER-FEATURE SERIAL CHAIN ║
                         ╚══════════════════════════╝
                         Feature N Research ──► Feature N Implement ──► Feature N Review
                                                                              │
                                                                        Feature N+1 Research
                                                                              │
                                                                              ▼
                                                                           ...until all done
                                                                              │
                          ╔══════════════════════════╗
                          ║  PHASE 3: COMPILER       ║
                          ╚══════════════════════════╝
                         Compiler (verify, test, README)
                              │
                         Deploy + Cleanup
```

### Phase 1 — System Architecture

The Architecture card researches:
- Stack-specific best practices (Laravel conventions, folder structure)
- Database schema design for the domain
- Package/library recommendations
- Security patterns (auth, validation, CSRF, XSS protection)
- API design patterns (RESTful conventions, status codes)

Output: `findings/architecture.md` with concrete decisions and code snippets.

### Phase 2 — Per-feature implementation (serial chain)

Each feature card does:

**Research:** Look up docs and examples for the feature's implementation. For example, the "auth" feature research reads Laravel docs on Breeze/Jetstream, Sanctum tokens, and middleware.

**Implement (code):** Read the architecture findings + feature research, then write ACTUAL CODE FILES to the project directory. Not markdown — real PHP, JS, Blade, CSS files.

**Review:** Code review — check for bugs, security issues, naming conventions, test coverage.

### Phase 3 — Compiler

The Compiler card:
1. Verifies all features are present (files exist, routes registered, configs set)
2. Runs the test suite
3. Fixes any integration gaps between features
4. Writes `README.md`
5. Marks the project as complete

---

## Worker Profiles

| Profile | Model | Tools | Role |
|---------|-------|-------|------|
| researcher | deepseek-v4-flash | terminal, file, web, browser, delegation | Architecture decisions + feature-specific research |
| writer | deepseek-v4-flash | terminal, file | Code implementation. Writes real source files. |
| reviewer | deepseek-v4-flash | terminal, file, web | Code review + testing |

Same config as deep-study:

```yaml
# profiles/researcher/config.yaml
model:
  default: deepseek-v4-flash
  provider: opencode-go
  base_url: https://opencode.ai/zen/go/v1
toolsets:
- terminal
- file
- web
- browser
- delegation
delegation:
  max_concurrent_children: 10
  max_async_children: 5
memory:
  memory_enabled: false
  user_profile_enabled: false
compression:
  threshold: 0.4
  target_ratio: 0.15
  protect_last_n: 15
  hygiene_hard_message_limit: 120
agent:
  max_turns: 120
```

```yaml
# profiles/writer/config.yaml
model:
  default: deepseek-v4-flash
  provider: opencode-go
  base_url: https://opencode.ai/zen/go/v1
toolsets:
- terminal
- file
memory:
  memory_enabled: false
  user_profile_enabled: false
compression:
  threshold: 0.4
  target_ratio: 0.15
  protect_last_n: 5
  hygiene_hard_message_limit: 50
agent:
  max_turns: 30    # coding may take more turns
```

```yaml
# profiles/reviewer/config.yaml
model:
  default: deepseek-v4-flash
  provider: opencode-go
  base_url: https://opencode.ai/zen/go/v1
toolsets:
- terminal
- file
- web
memory:
  memory_enabled: false
  user_profile_enabled: false
compression:
  threshold: 0.4
  target_ratio: 0.15
  protect_last_n: 5
  hygiene_hard_message_limit: 50
agent:
  max_turns: 15
```

---

## Directory Structure

```
/root/build-app/{App-Slug}/
├── app/                       ← THE ACTUAL PROJECT (Laravel, Flask, etc.)
│   ├── app/                   ← App source code
│   ├── database/              ← Migrations, seeders
│   ├── routes/                ← Route definitions
│   ├── resources/             ← Views, frontend assets
│   ├── tests/                 ← Test files
│   └── ...
├── research/                  ← Research subagent raw outputs
│   └── architecture/
├── findings/                  ← Consolidated research
│   ├── architecture.md
│   └── fea-{type}.md
├── study-state.json
└── features.json
```

The runner does NOT scaffold the project — that's your job in Phase 0 (`composer create-project`, `laravel new`, etc.). The workspace's `app/` directory is where the project lives.

---

## Essential Pitfalls

| Symptom | Cause | Fix |
|---------|-------|------|
| **Code conflicts between features** | Two features modify the same file | Compiler detects and merges. Review gate catches this. |
| **Missing imports/dependencies** | Developer forgot to add package | Review checks `composer.json` for completeness. |
| **Tests fail after compiler** | Features were not integrated | Compiler runs test suite. Fix failures before marking done. |
| **Architecture not followed** | Developer ignored architecture doc | Review gate cross-checks implementation against architecture. |
| **Database migration order wrong** | Features created migrations in wrong order | Compiler fixes migration ordering. |
| **Frontend doesn't connect to backend** | API routes changed during development | Compiler + testing catches this. |

---

## References

- `templates/soul-architect.md` — Architecture research SOUL
- `templates/soul-developer.md` — Code implementation SOUL
- `templates/soul-reviewer.md` — Code review SOUL
- `scripts/deep-code-runner.py` — Board creation script
- `scripts/kanban-watchdog.py` — Cron progress checker
