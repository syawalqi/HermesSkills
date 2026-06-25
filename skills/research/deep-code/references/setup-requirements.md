# Deep Code: Setup Requirements

## Required Profiles

Same three profiles as deep-study and deep-paper — `researcher`, `writer`, `reviewer`. Must already exist with working config.

## Writer max_turns

The writer profile needs `max_turns: 30` (not 10) because coding tasks involve multiple file writes and iterations.

```yaml
# profiles/writer/config.yaml (section)
agent:
  max_turns: 30
```

## Project Scaffolding

Before running the pipeline, scaffold the project:

**Laravel:**
```bash
composer create-project laravel/laravel /root/build-app/{slug}/app
```

**Flask:**
```bash
mkdir -p /root/build-app/{slug}/app
cd /root/build-app/{slug}/app
python3 -m venv .venv
pip install flask
```

**Node/Express:**
```bash
mkdir -p /root/build-app/{slug}/app
cd /root/build-app/{slug}/app
npm init -y
npm install express
```

## Workspace Structure

```
/root/build-app/{slug}/
├── findings/           ← Research outputs (auto-created)
├── research/           ← Subagent raw outputs (auto-created)
├── app/                ← YOUR PROJECT (you scaffold this)
│   ├── app/
│   ├── config/
│   ├── database/
│   ├── resources/
│   ├── routes/
│   ├── tests/
│   └── ...
├── features.json       ← You create this
└── study-state.json    ← Auto-created
```
