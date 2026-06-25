---
name: web-development
description: "Web application development patterns, domain knowledge map, and common frontend/backend pitfalls — from HTTP fundamentals to microservices architecture."
version: 1.1.0
author: Hermes Agent
metadata:
  hermes:
    tags: [web-development, flask, tailwind, css, layout, api-integration, openai, domain-map, full-stack]
    related_skills: [debugging, software-development, deep-study]
---

# Web Development

Class-level knowledge for building and debugging web applications — Flask/Laravel backends, Tailwind CSS layouts, and API/client patterns.

## When to Load

- Building or debugging a web app (Flask, Laravel, any framework)
- Working on CSS layout issues, especially with Tailwind
- Integrating an LLM/OpenAI-compatible API into a web app
- Debugging frontend-behavior issues (scroll, overflow, flex)

---

## 1. Flask Web App Quick Reference

### OpenAI-compatible API Client

When using the OpenAI Python SDK to talk to a non-OpenAI provider (e.g. opencode.ai, DeepSeek):

```python
client = OpenAI(
    api_key=os.getenv('OPENCODE_GO_API_KEY'),
    base_url='https://opencode.ai/zen/go/v1',
    timeout=300.0,       # test generation can be slow
    max_retries=2,
)
```

**Provider quirk — `tools` required:** Some providers (opencode.ai DeepSeek V4 Flash) return **empty content** if the `tools` parameter is absent, even when no tool calling is needed. Always pass `tools=[...]` with `tool_choice="none"`:

```python
response = client.chat.completions.create(
    model=MODEL,
    messages=messages,
    tools=TOOLS,            # ← required even if not tool-calling
    tool_choice="none",     # ← tells the model to just respond normally
)
```

Without this, the model returns `content: ''` with `finish_reason: stop`.

### JSON Parsing from LLM Output

LLMs return malformed JSON regularly — unescaped newlines inside strings, trailing commas, markdown code fences, or extra prose. Parse defensively in stages:

```python
import re
import json

def parse_llm_json(content):
    if not content:
        raise json.JSONDecodeError("Empty content", "", 0)
    content = content.strip()
    # Strip markdown code fences
    if content.startswith('```'):
        lines = content.split('\n', 1)
        content = lines[1] if len(lines) > 1 else ''
    if content.endswith('```'):
        content = content.rsplit('```', 1)[0]
    content = content.strip()
    if content.startswith('json'):
        content = content[4:].strip()
    # strict=False allows literal newlines inside string values
    try:
        return json.loads(content, strict=False)
    except json.JSONDecodeError:
        pass
    # Fix trailing commas before ] or }
    content = re.sub(r',\s*([\]}])', r'\1', content)
    try:
        return json.loads(content, strict=False)
    except json.JSONDecodeError:
        raise
```

**`strict=False` is the most important fix** — Python's `json.loads` rejects control characters (newlines, tabs) in strings by default. LLMs frequently put literal newlines inside string values. Without `strict=False`, you get "Unterminated string" errors.

**Robust extraction from arbitrary text** (when JSON is embedded in prose with extra text before/after):
```python
def extract_json_object(text):
    start = text.find('{')
    end = text.rfind('}')
    if start != -1 and end != -1 and end > start:
        return text[start:end + 1]
    raise ValueError("No JSON object found")
```

### Dynamic Fallback Data Generation

When using the LLM to generate structured test/quiz content, generation is inherently unreliable. Use a **two-tier strategy**:

```python
# Tier 1 — try LLM with retries
for attempt in range(3):
    try:
        data = generate_via_llm(difficulty, seed, topic)
        break
    except Exception:
        # Tier 2 — pre-built fallback from templates
        data = random.choice(FALLBACK_SETS)
```

Build many fallback sets programmatically from template pools:
```python
COMPANIES = ["Apex Corp", "NexGen", "Blue Horizon"]
PEOPLE = ["Anita Wijaya", "Budi Hartono"]
CITIES = ["Jakarta", "Surabaya", "Bandung"]

def build_fallback(topic, idx):
    company = COMPANIES[idx % len(COMPANIES)]
    person = PEOPLE[idx % len(PEOPLE)]
    return [
        {"id": 1, "title": f"{company} Announcement", "text": f"...{person}...{topic}..."},
    ]

FALLBACK_SETS = [build_fallback(t, i) for i, t in enumerate(TOPIC_POOL[:15])]
```

This ensures each student gets unique content even when the LLM fails.

---

## 2. Tailwind / CSS Layout Patterns

### Scrollable flex children (`min-h-0` trap)

**Problem:** A `flex-1` child with `overflow-y-auto` does NOT scroll — instead, the parent grows to fit the content.

**Root cause:** In CSS flexbox, a flex item's `min-height` defaults to `auto` (its content height), which prevents it from shrinking below its natural size. `overflow: auto` only creates a scroll container when the element *can* shrink below its content — but with `min-height: auto`, it can't.

**Fix:** Add `min-h-0` (Tailwind for `min-height: 0`) to either:
1. The **scroll container** itself
2. The **flex parent** of the scroll container

```html
<!-- Parent flex container -->
<div class="flex-1 flex flex-col min-h-0">
    <!-- Scrollable child -->
    <div class="flex-1 overflow-y-auto min-h-0">
        ...content...
    </div>
</div>
```

This overrides the `auto` default and lets the element shrink to its allocated flex space, at which point `overflow-y-auto` kicks in.

**Applies to both** `flex-col` (vertical) and `flex-row` (horizontal) layouts. Same principle applies with `min-w-0` for horizontal overflow.

### Two-column test layout

For side-by-side passage + question views (e.g. reading tests), use a responsive grid with independently scrollable columns:

```html
<div class="grid grid-cols-1 lg:grid-cols-5 gap-4 flex-1 min-h-0 overflow-hidden">
    <div class="lg:col-span-2 overflow-y-auto">...</div>
    <div class="lg:col-span-3 overflow-y-auto">...</div>
</div>
```

The parent needs `overflow-hidden` + `min-h-0` to constrain the grid's height.

### Centered chat with constrained bubble width

```html
<div class="max-w-2xl mx-auto space-y-3">
    <div class="rounded-xl px-3.5 py-2.5 sm:max-w-[75%] max-w-[85%]">
        ...message content...
    </div>
</div>
```

---

## 3. Markdown Rendering in Web Chat

To render markdown safely in a web chat UI:

1. Use `marked` for parsing (CDN: `marked.min.js`)
2. Use `DOMPurify` for HTML sanitization (CDN: `purify.min.js`)
3. Render via Alpine.js `x-html` directive

```javascript
renderMd(text) {
    if (!text) return '';
    const raw = marked.parse(text, { breaks: true, gfm: true });
    return DOMPurify.sanitize(raw);
}
```

```html
<div x-html="renderMd(m.text)"></div>
```

**Important:** `marked` + `DOMPurify` scripts must be loaded BEFORE Alpine.js, or marked must be synchronous.

---

## 4. Common Pitfalls

### Patch tool diff markers
When using the `patch` tool, verify the result doesn't contain literal diff markers (`+` / `-` at line starts):
```bash
grep -n '^+ ' file
grep -n '^- ' file
```
If found, remove them with a second patch call or a direct file write.

### LLM test generation reliability
For AI-generated test content:
- Always have fallback datasets for when the LLM fails
- Use a retry loop (3 attempts) with fallback on each failure
- Make fallback seeds unique to avoid DB constraint violations
- Use a topic pool to seed content variety, not just a generic prompt

---

## References

- `references/tailwind-scroll-gotchas.md` — CSS flexbox `min-h-0` trap and other scroll-related patterns
- `references/web-development-domain-map.md` — 41-chapter comprehensive domain map (7 parts: foundations, frontend, backend, databases, security, deployment, advanced). Use this as a checklist/taxonomy when scoping a full-stack project or teaching web development.

## Domain Knowledge Map

When you need a comprehensive overview of the web development landscape (beyond implementation patterns), load the domain map reference:

```python
skill_view(name="web-development", file_path="references/web-development-domain-map.md")
```

This covers 41 topics across 7 parts — from how the web works (HTTP, DNS, TCP/IP) through frontend frameworks, backend APIs, databases, security (OWASP Top 10), deployment (Docker, CI/CD, cloud), all the way to professional concerns (performance, testing, observability, microservices).
