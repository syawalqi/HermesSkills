# LLM Benchmark Execution Pattern

Pattern for running CLI-based LLM benchmarks across multiple configurations.

## Setup

1. **Verify all modes work independently** before writing the benchmark runner:
```bash
# Test each mode with a simple prompt
/usr/local/bin/arahin route --mode bare "Test prompt" 2>&1 | head -15
/usr/local/bin/arahin route --mode pipeline "Test prompt" 2>&1 | head -15
/usr/local/bin/arahin route --mode agent "Test prompt" 2>&1 | head -15
```

2. **Check API key validity** — a running service doesn't mean the key works:
```bash
curl -s -w "\nHTTP %{http_code}" "https://api.endpoint/v1/chat/completions" \
  -H "Authorization: Bearer $KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"model-name","messages":[{"role":"user","content":"hi"}],"max_tokens":5}'
```

3. **Check env var export** — Go binaries need `export`, not just `source`:
```bash
source /etc/default/service && export LLM_API_KEY && arahin route --mode agent "test"
```

## Dataset Format (MSNTB-style)

```json
[
  {
    "id": "PROMPT-001",
    "difficulty": "easy|medium|hard",
    "prompt": "Indonesian route description",
    "ground_truth": [
      {"name": "Place Name", "lat": -6.xxxx, "lng": 106.xxxx}
    ]
  }
]
```

**Distribution**: 35 easy (2 stops), 40 medium (3 stops), 25 hard (4-5 stops)

## Runner Pattern

```python
import subprocess, json, re, time

def run_arahin(prompt, mode, timeout=120):
    """Run arahin route CLI and parse waypoints from output."""
    cmd = f'source /etc/default/arahin-web && export LLM_API_KEY && /usr/local/bin/arahin route --mode {mode} "{prompt}"'
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    
    waypoints = []
    for line in result.stdout.split('\n'):
        # Parse: "  START PlaceName (-6.1754, 106.8272)"
        # or:    "  • PlaceName (-6.1754, 106.8272)"
        match = re.search(r'(.+?)\s+\((-?\d+\.\d+),\s+(\d+\.\d+)\)', line)
        if match:
            name = match.group(1).strip().lstrip('START•END ')
            waypoints.append({
                "name": name,
                "lat": float(match.group(2)),
                "lng": float(match.group(3))
            })
    return waypoints
```

## Scoring

```python
import math

def haversine_km(lat1, lng1, lat2, lng2):
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng/2)**2
    return R * 2 * math.asin(math.sqrt(a))

def match_waypoint(pred, gt, threshold_km=1.0):
    """Match by name (case-insensitive contains) or coordinate proximity."""
    name_match = gt["name"].lower() in pred["name"].lower() or pred["name"].lower() in gt["name"].lower()
    dist_match = haversine_km(pred["lat"], pred["lng"], gt["lat"], gt["lng"]) < threshold_km
    return name_match or dist_match

def score_prompt(predictions, ground_truth):
    tp = sum(1 for p in predictions if any(match_waypoint(p, gt) for gt in ground_truth))
    fp = len(predictions) - tp
    fn = len(ground_truth) - tp
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
    return {"precision": precision, "recall": recall, "f1": f1}
```

## Pre-Execution Checklist (Plan-Paper Alignment)

Before running any benchmark, verify the plan covers everything the paper promises:

1. **Configurations matrix:** Read Section IV (Evaluation Methodology) and count all configurations. The paper defines N modes × M models = N×M total configs. Does the plan cover all of them?
   - Example: Paper has 3 architectures × 2 models = 6 configs → plan needs 600 calls, not 300.

2. **Baselines:** Check RQ2 or equivalent. What baselines does the paper list? Google Maps, OR-Tools, other APIs? Are they free/accessible? If a baseline is paid (Google Maps), note it explicitly and decide: use it or revise the paper.

3. **Dataset coverage:** Does the dataset cover all regions/scenarios the paper mentions? Distribution matches paper description?

4. **Metrics:** Does the scoring script compute all metrics the paper's evaluation section lists? (P/R/F1, Kendall Tau, distance, time, etc.)

5. **Output format:** Will the results produce tables/charts that map directly to the paper's result section structure?

## Pitfalls

1. **Pipeline crashes on failed routes** — must append nil to segments slice when GetRoute fails, otherwise index out of range panic. Fixed in `cmd/route.go`.

2. **Agent mode needs exported env vars** — `source` alone doesn't export. Must `export LLM_API_KEY` before calling binary.

3. **GDrive API key redaction** — terminal tool redacts API keys in output. Write keys via `python3 -c "..."` to avoid redaction issues.

4. **Agent mode is slow** — ~10s/prompt vs ~2s for bare. Budget 30 min for 100 prompts × agent mode.

5. **Resumable runner** — For 300+ call benchmarks, save results after each prompt and support `--resume`. Pattern:
   ```python
   # Save incrementally (after each prompt)
   with open(f"results/results_{mode}.json", "w") as f:
       json.dump(mode_results, f, ensure_ascii=False, indent=2)
   
   # Resume: load existing and skip completed
   parser.add_argument("--resume", action="store_true")
   if args.resume:
       existing = json.load(open(f"results/results_{mode}.json"))
       done_keys = {(r["id"], r["mode"]) for r in existing}
   # Skip if (prompt_id, mode) already in done_keys
   ```
   This prevents losing 25+ minutes of API calls on interruption.

6. **rclone copy to GDrive file** — `rclone copy local.md gdrive:path/file.md` FAILS when the destination already exists (rclone tries to create a directory). Fix: copy to the directory instead: `rclone copy local.md gdrive:path/`. The file keeps its original name.

7. **Set subprocess timeout** — agent mode can loop. Set 120s timeout per call to prevent hangs.

8. **Never cite unverified F1/accuracy numbers from other papers.** When writing the Discussion/Related Work comparison, don't invent specific scores for other systems (e.g., "AgentTravel achieved F1=0.82"). Either verify the actual number from the paper, or use qualitative comparisons ("ARAHIN achieves higher accuracy than reported in X"). Fabricated comparison numbers are academic misconduct and will be caught during review.

## Results Upload

```bash
rclone copy /path/to/results/ gdrive:Hermes-Profiles/researcher/<PROJECT>/output/benchmark-results/
```
