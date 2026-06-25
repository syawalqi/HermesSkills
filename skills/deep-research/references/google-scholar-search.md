# Google Scholar Search via curl

When `web_search` tool is unavailable (cron jobs, terminal context), use curl to scrape Google Scholar directly.

## Basic Search

```bash
curl -s "https://scholar.google.com/scholar?q=QUERY&hl=en&as_sdt=0%2C5&as_ylo=2020" \
  -H "User-Agent: Mozilla/5.0" 2>&1 | \
  grep -oP '<h3[^>]*>.*?</h3>' | sed 's/<[^>]*>//g' | head -10
```

## Parameters

| Param | Description | Example |
|-------|-------------|---------|
| `q` | Search query (URL-encoded) | `e+commerce+agricultural+Indonesia` |
| `hl` | Language | `en` (English), `id` (Indonesian) |
| `as_sdt` | Scholar type | `0,5` (all results) |
| `as_ylo` | Year from | `2020` |
| `as_yhi` | Year to | `2026` |

## URL Encoding

Spaces → `+` or `%20`. Special chars → URL-encoded.

```bash
# Simple query
q=e-commerce+agricultural+products+Indonesia

# With quotes (exact phrase)
q=%22direct+to+consumer%22+agriculture+farmers

# With site filter
q=mushroom+cultivation+site%3Ascholar.google.com
```

## Extracting More Than Titles

### Title + Snippet
```bash
curl -s "https://scholar.google.com/scholar?q=QUERY&hl=en" \
  -H "User-Agent: Mozilla/5.0" | \
  grep -oP '(?<=<h3[^>]*>).*?(?=</h3>)|(?<=<div class="gs_rs">).*?(?=</div>)' | \
  sed 's/<[^>]*>//g'
```

### Title + URL + Snippet (full extract)
```python
import re, subprocess

def scholar_search(query, max_results=10):
    url = f"https://scholar.google.com/scholar?q={query}&hl=en&as_sdt=0%2C5"
    result = subprocess.run(['curl', '-s', url, '-H', 'User-Agent: Mozilla/5.0'],
                          capture_output=True, text=True)
    html = result.stdout
    
    titles = re.findall(r'<h3[^>]*>(.*?)</h3>', html, re.DOTALL)
    urls = re.findall(r'<a href="(https?://[^"]*)"[^>]*class="gs_a"', html)
    snippets = re.findall(r'<div class="gs_rs">(.*?)</div>', html, re.DOTALL)
    
    results = []
    for i in range(min(len(titles), max_results)):
        title = re.sub(r'<[^>]*>', '', titles[i]).strip()
        url = urls[i] if i < len(urls) else ''
        snippet = re.sub(r'<[^>]*>', '', snippets[i]).strip() if i < len(snippets) else ''
        results.append({'title': title, 'url': url, 'snippet': snippet})
    return results
```

## Limitations

- **Rate limiting:** ~1 req/sec. Add `sleep 1` between batch requests.
- **CAPTCHA:** Google may block VPS IPs after many requests. Use `as_ylo`/`as_yhi` to narrow results and reduce requests.
- **No full text:** Only titles, snippets, and links. Use `web_extract` or browser for full abstracts.
- **Indonesian queries:** Use `hl=id` for better Indonesian results.

## Batch Search for Literature Review

```bash
queries=(
    "e-commerce agricultural products direct consumer Indonesia"
    "mushroom cultivation smallholder farmers economic"
    "middlemen agriculture supply chain farmer margin"
    "inventory management system web-based agricultural"
)

for q in "${queries[@]}"; do
    echo "=== $q ==="
    curl -s "https://scholar.google.com/scholar?q=$(echo $q | tr ' ' '+')&hl=en&as_sdt=0%2C5&as_ylo=2020" \
      -H "User-Agent: Mozilla/5.0" | \
      grep -oP '<h3[^>]*>.*?</h3>' | sed 's/<[^>]*>//g' | head -5
    sleep 1
done
```
