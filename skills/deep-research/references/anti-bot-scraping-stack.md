# Anti-Bot Scraping Stack (Reference)

Knowledge base about bypassing bot detection for web research. Collected from Reddit community (r/hermesagent, June 2026) and Oxford China Policy Lab research.

## The Firecrawl + Camofox Stack

A self-hosted, $0/month stack for bypassing bot detection:

### Components
| Component | Purpose | Cost |
|-----------|---------|------|
| **Firecrawl** (self-hosted) | Web extraction + search, 5 Docker containers | Free (open source) |
| **SearXNG** | Multi-engine search backend, no API keys | Free (open source) |
| **Camofox** | Firefox fork with C++ fingerprint spoofing | Free (open source) |
| **Privoxy** | HTTP → SOCKS5 bridge for Docker containers | Free (open source) |
| **SSH SOCKS5 tunnel** | Routes through home device via Tailscale | Free (Tailscale free tier) |
| **Residential IP** | Home internet connection via Raspberry Pi | $0 (existing connection) |

### How It Works
```
Server → Docker (Firecrawl) → Privoxy → SSH Tunnel → Tailscale → Raspberry Pi → Home Internet → Website
                                                                                      ↑
                                                                              Real residential IP
```

### Why It Works
1. **Firecrawl** handles JS rendering, anti-bot bypass, structured extraction
2. **Camofox** spoofs browser fingerprints (canvas, WebGL, audio, plugins) — passes Cloudflare, Akamai, Datadome
3. **Residential IP** via home Raspberry Pi — bot detectors see a real ISP customer, not a datacenter
4. **SearXNG** aggregates multiple search engines without API keys or rate limits

### Tested Against
- ✅ ESPNcricinfo, Ticketmaster, Nike, Instacart, Amazon, Cloudflare
- ✅ All return full pages, no "Access Denied"

### Limitations
- Requires a Raspberry Pi or similar device at home
- Requires Tailscale or similar VPN for tunneling
- 5 Docker containers need ~3 GB RAM (won't fit on small VPS)
- Home internet must be always-on

## Residential IP: Why VPS IPs Get Blocked

| IP Type | Example | Bot Detection |
|---------|---------|---------------|
| **Datacenter** | 160.187.143.75 (ServerJumbo) | 🚫 Blocked — on every blocklist |
| **Residential** | Home ISP (Telkom, IndiHome) | ✅ Accepted — looks like real user |

Bot detectors maintain lists of:
- All hosting provider IP ranges (AWS, Hetzner, ServerJumbo, etc.)
- Cloud provider ranges (GCP, Azure, Oracle)
- VPN/proxy exit nodes

**A VPS will always be a datacenter IP.** The only way to get residential is to route through an actual home connection.

## Reddit Scraping (Updated June 2026)

**The `.json` trick no longer works.** Reddit returns 403 for all automated requests:

```bash
# This FAILS with 403:
curl -s "https://www.reddit.com/r/subreddit/comments/ID/.json" \
  -H "User-Agent: ..."
```

**Workarounds:**
1. Ask the user to paste/screenshot the content
2. Use Google cache (sometimes works)
3. Use web archive (if page was cached)
4. Accept that Reddit is inaccessible from VPS

## Grey-Market API Proxy Industry

Based on Oxford China Policy Lab research (Zilan Qian, May 2026):

### The "Transfer Station" Network
```
Stolen Credit Cards → Bulk Account Registration → Free Credits/Corporate Discounts
                              ↓
                    Verification Bypass (people paid ~$30/account)
                              ↓
                    API Proxy ("Transfer Station") → Resold at 10% of official price
                              ↓
                    User Prompts Logged → Sold as Training Data
```

### Tactics
| Tactic | How It Works |
|--------|-------------|
| **Bulk account farming** | Register hundreds of accounts using free credits, corporate discounts, or stolen cards |
| **Verification bypass** | Recruit people in low-income countries for ~$30/account |
| **Model substitution** | Advertise "Opus" → route to Haiku/Sonnet/Qwen |
| **Prompt harvesting** | Log every prompt + response → sell as training datasets |

### CISPA Helmholtz Audit (17 proxy services)
- Services advertising "Gemini-2.5" scored 37% on medical benchmarks (official: 84%)
- Users requesting Claude Opus received Sonnet or Chinese models
- Outputs relabeled to match what customers paid for

### Anthropic Response
- Feb 2026: ~24,000 fraudulent accounts identified (DeepSeek, Moonshot AI, MiniMax)
- Added photo ID + live selfie verification
- Each new control generates a corresponding evasion market

## VPS Limitations for Scraping

| Spec | Typical Small VPS | Firecrawl Requirement |
|------|-------------------|----------------------|
| **RAM** | 2-4 GB | ~3 GB (5 containers) |
| **CPU** | 1-2 vCPUs | 2+ recommended |
| **Disk** | 20-40 GB | 10+ GB |

**Realistic alternatives for small VPS:**
- SearXNG only (~200 MB RAM) — fixes search engine blocks
- curl + user agent rotation — basic scraping
- Accept that some sites block you — focus on accessible sources
