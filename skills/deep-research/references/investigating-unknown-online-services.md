# Investigating Unknown Online Services

When researching an unknown or suspicious online service (API proxies, SaaS tools, digital products), follow this structured investigation pattern.

## Investigation Checklist

### 1. Domain & Infrastructure
```
whois <domain>                    # Registration date, registrar, expiry
dig +short <domain>               # IP address
dig +short -x <IP>                # Reverse DNS (reveals hosting provider)
dig +short <subdomain>.<domain>   # Subdomain enumeration
echo | openssl s_client ...       # SSL cert details (issuer, expiry)
```

**Subdomains to check:** `api`, `admin`, `portal`, `app`, `dashboard`, `docs`, `dev`, `staging`, `beta`, `panel`, `web`

**Red flags:**
- Domain registered < 6 months ago
- WHOIS redacted + no company info
- 1-year registration (common for fly-by-nights)
- Hosting on shared/cheap VPS (ServerJumbo, Hostinger, etc.)

### 2. Company Identity
- Search for PT/CV/UD (Indonesian company types) + domain name
- Check Indonesian business registry (ahli.id, oss.go.id)
- Look for NIB (Nomor Induk Berusaha) or NPWP (tax ID)
- Check Shopee/Tokopedia store (search for the brand name)
- Look for LinkedIn, GitHub, social media presence

**Red flags:**
- No registered company
- No physical address beyond city name
- No team page or about page
- Only Telegram/WhatsApp contact

### 3. Documentation & API
- Try `/docs`, `/api-docs`, `/swagger`, `/openapi.json`
- Check for SDK integration guides
- Look for error code documentation
- Check if API endpoints actually work (not just return generic JSON)

### 4. Technical Claims Verification
| Claim | How to Verify |
|-------|---------------|
| "SHA-256 encryption" | SHA-256 is hashing, not encryption — misleading terminology |
| "Edge optimization" | Check server location vs user base |
| "99.9% uptime" | No SLA backing = empty claim |
| "Full API compatibility" | Test actual API calls, not just documentation |

### 5. Pricing Sustainability Analysis
Calculate: `cost_per_request × max_requests > subscription_price?`

If yes → service is losing money → investigate how:
- Model substitution (route to cheaper model)
- Stolen/bulk-farmed API keys
- Free credit abuse
- Prompt harvesting (your data = their product)

### 6. External Search Patterns
- `"brand name" scam OR penipuan OR complaint`
- `"brand name" site:reddit.com OR site:kaskus.co.id`
- `"brand name" site:github.com`
- `"brand name" review OR ulasan`
- `"phone number" OR "email" "brand name"`

**Note:** Search engines may block VPS IPs with CAPTCHAs. Fall back to local site exploration.

### 7. Grey-Market API Proxy Red Flags
Based on Oxford China Policy Lab research (May 2026):

1. **Pricing < 30% of official API cost** → mathematically unsustainable
2. **Operates on Telegram/Shopee** → common for grey-market services
3. **"Model rewrite" or "internal routing"** → may substitute models
4. **No privacy policy** → prompts may be logged and resold
5. **Subscription model (not per-token)** → hides actual token costs
6. **Unsupported model versions listed** → may be routing to different models

**Known pattern:** Services resell access at 10% of official rates using stolen credentials, model substitution, and prompt harvesting for training data resale.

**Key sources:**
- Oxford China Policy Lab research (Zilan Qian, May 2026)
- CISPA Helmholtz Center audit of 17 proxy services
- Anthropic disclosure of 24,000 fraudulent accounts (Feb 2026)
- Tom's Hardware reporting on "transfer station" networks

## Output Format

Structure findings as:
```
## Service: [Name]
### Infrastructure
- Domain, hosting, SSL, subdomains

### Company
- Registration, location, team, contact

### Technical
- API docs, endpoints, actual functionality

### Pricing Analysis
- Cost math, sustainability assessment

### Trust Assessment
- Red flags, missing information, risk level

### Sources
- All URLs and evidence
```
