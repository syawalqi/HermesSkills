# Tiered Web Fetch for Deep Study Research

## Why

Each Playwright/Chromium browser session consumes ~200 MB RSS.
With 5 parallel research sub-agents, that's ~1 GB just for fetching web pages — the single biggest RAM bottleneck in deep study.

## The tiered approach

Sub-agents get `terminal`+`file`+`web` only — no `browser` tool.
The main researcher keeps `browser` for JS-only fallback.

| Tier | Method | RAM | JS? | When |
|------|--------|:---:|:---:|------|
| 1 | `lynx -dump -nolist 'URL'` | ~5 MB | ❌ | Default — most HTML pages |
| 1 | `curl -sL 'URL'` | ~0 MB | ❌ | APIs, JSON, raw HTML, docs |
| 2 | `python3 -c "import requests; ..."` | ~5 MB | ❌ | Need to parse/extract |
| 3 | `browser` tool (main researcher only) | ~200 MB | ✅ | **Last resort** — JS-only sites |

## Savings

~200 MB/sub-agent × 5 sub-agents = **~1 GB saved per research wave**.
On a 3.7 GB VPS, this is the difference between 10 concurrent sessions vs crashing.

## lynx tips

```bash
# Fetch a page as clean text
lynx -dump -nolist 'https://example.com'

# With custom user-agent
lynx -useragent='Mozilla/5.0' -dump -nolist 'https://example.com'

# With accept language
lynx -accept_all_cookies -dump -nolist 'https://example.com'
```

## curl tips

```bash
# Follow redirects, silent
curl -sL 'https://example.com'

# With headers
curl -sL -H 'Accept: application/json' 'https://api.example.com'

# Save to file
curl -sL 'https://example.com' -o /tmp/page.html
```

## When to escalate to browser

Try lynx/curl first. If the output is:
- Empty (`curl` returns nothing useful)
- A captcha/login wall
- "JavaScript required" message
- A JSON shell that needs JS to render

Then skip the source and find an alternative on the same topic.
Only escalate to `browser` if no alternative source covers the needed information.
