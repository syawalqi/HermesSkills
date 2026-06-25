# Live API Verification Reference

Public JSON endpoints that return verifiable data for research fact-checking. Use `terminal + curl` or `browser_navigate` to fetch live data instead of relying on model knowledge.

## Vulnerability & Exploit Data

### CISA Known Exploited Vulnerabilities (KEV)
```bash
# Full catalog
curl -s "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"

# Get count
curl -s "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json" \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print(f'Total KEV entries: {len(d[\"vulnerabilities\"])}')"

# Filter by date range
curl -s "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json" \
  | python3 -c "import json,sys; d=json.load(sys.stdin); [print(f'{v[\"cveID\"]} - {v[\"vulnerabilityName\"][:60]}') for v in d['vulnerabilities'][:5]]"
```

### EPSS — Exploit Prediction Scoring System
```bash
# Most recent scores for first 100 CVEs
curl -s "https://api.first.org/data/v1/epss"

# Total CVEs scored in current model
curl -s "https://api.first.org/data/v1/epss?limit=1" \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print(f'Total scored: {d[\"total\"]}')"

# Single CVE score
curl -s "https://api.first.org/data/v1/epss?cve=CVE-2024-XXXXX"

# Batch CVE scores
curl -s "https://api.first.org/data/v1/epss?cve=CVE-2024-0001,CVE-2024-0002"

# Score for a specific date (historical)
curl -s "https://api.first.org/data/v1/epss?cve=CVE-2024-XXXXX&date=2024-03-01"

# Paginate: offset parameter
curl -s "https://api.first.org/data/v1/epss?offset=1000&limit=100"
```

### NVD (National Vulnerability Database)
```bash
# Single CVE detail (API 2.0)
curl -s "https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2024-XXXXX"

# Recent CVEs (last 30 days)
curl -s "https://services.nvd.nist.gov/rest/json/cves/2.0?lastModStartDate=2024-01-01T00:00:00.000&lastModEndDate=2024-12-31T23:59:59.999"

# CVSS v3.1 base score extraction
curl -s "https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2024-XXXXX" \
  | python3 -c "import json,sys; d=json.load(sys.stdin); v=d['vulnerabilities'][0]['cve']['metrics']['cvssMetricV31'][0]['cvssData']; print(f'CVSS: {v[\"baseScore\"]} / {v[\"baseSeverity\"]}')"
```

## Frameworks & Standards

### NIST CSF
```bash
# Check CSF 2.0 is current
curl -sL "https://www.nist.gov/cyberframework" | grep -oP 'CSF 2\.0|February 2024|Govern'
```

### MITRE ATT&CK
```bash
# Check a specific technique exists
curl -sL "https://attack.mitre.org/techniques/T1003/001/" | grep -oP '<title>.*?</title>'
```

## Research & Academic

### arXiv
```bash
# Batch paper metadata
curl -s "https://export.arxiv.org/api/query?id_list=2403.02713,2304.07061"

# Search by category
curl -s "https://export.arxiv.org/api/query?search_query=cat:cs.CR&max_results=5"

# Extract title and authors
curl -s "https://export.arxiv.org/api/query?id_list=2403.02713" \
  | grep -oP '<title>.*?</title>|<author>.*?</author>'
```

### Semantic Scholar
```bash
# Paper lookup by DOI
curl -s "https://api.semanticscholar.org/graph/v1/paper/DOI:10.1109/SP.1987.10001"

# Search papers
curl -s "https://api.semanticscholar.org/graph/v1/paper/search?query=zero+trust+security&limit=5"
```

### Google Scholar (HTML scrape — may be blocked on VPS IPs)
```bash
# Use browser_navigate instead for Google Scholar
browser_navigate("https://scholar.google.com/scholar?q=bell+lapadula+model+security")
```

## Security Tools & Infrastructure

### Shodan
```bash
# Service search (free API key required)
curl -s "https://api.shodan.io/shodan/host/search?key=YOUR_KEY&query=product:nginx"
```

### crt.sh — Certificate Transparency
```bash
# Subdomains for a domain
curl -s "https://crt.sh/?q=example.com&output=json" | python3 -c "import json,sys; d=json.load(sys.stdin); [print(x['name_value']) for x in d]"
```

## General Pattern

```python
# Python template for extracting specific values from API responses
import json, sys
data = json.load(sys.stdin)
# Extract whatever you need
print(json.dumps(data, indent=2))
```

Piped through `terminal`:
```bash
curl -s "<API_URL>" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['key'])"
```
