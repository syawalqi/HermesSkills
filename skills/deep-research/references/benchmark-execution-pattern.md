# Research Benchmark Execution Pattern

End-to-end pattern for executing LLM benchmarks and writing paper results sections.

## Pipeline

```
1. Dataset Creation
   - Define ground truth (coordinates, labels, expected outputs)
   - Structure: JSON array with id, difficulty, prompt, ground_truth
   - Verify all ground truth entries exist before running
   - Distribution: match paper's claimed distribution (easy/medium/hard, regions)

2. Runner Script
   - Load dataset → for each prompt, run CLI/binary → parse output → save results
   - Handle timeouts gracefully (120s per call recommended for LLM APIs)
   - Save incrementally per prompt (enables resume after crash)
   - 1s delay between calls to avoid rate limiting
   - Resume flag built in (--resume picks up from existing results)

3. Scoring Script
   - Match extracted outputs against ground truth
   - Metrics: P/R/F1 for classification, distance-based matching for coordinates
   - Output: per-prompt CSV + aggregate tables + error analysis
   - Matching criterion: name match (case-insensitive) OR distance threshold (≤1km haversine)

4. Execution
   - Dry run first (3 prompts) to verify pipeline
   - Full run with background process + notify_on_complete
   - Log to file for debugging
   - Check progress via tail -5 on log file

5. Paper Section V
   - Tables: aggregate by config, by difficulty, error distribution
   - Head-to-head comparison: count wins/losses/ties
   - Error analysis: categorize failures (timeout, partial, over-extraction)
   - Discussion: implications, comparison with related work (ONLY verified numbers!)
```

## Pitfalls

- **Resume capability is critical** — 300+ LLM calls will take 20-30 minutes. Crashes happen. Incremental saves per prompt prevent losing progress.
- **Pipeline vs Bare can be identical** — If the pipeline mode uses the same LLM call as bare (just with tool dispatch), results may be identical. This is a valid finding, not a bug.
- **Agent mode is slower but better** — Agent mode (~10s/call) is 5x slower than bare (~2s/call) but typically shows significant improvement on complex prompts.
- **Never fabricate comparison numbers** — When writing Section V, only cite F1/accuracy scores from other papers if you've verified them from the actual source. Use qualitative comparisons otherwise.

## File Structure

```
benchmark/
├── dataset.json          # Ground truth data
├── generate_dataset.py   # Dataset generator
├── run_benchmark.py      # Main runner (subprocess calls)
├── score.py              # Scoring + analysis
├── results/
│   ├── results_all.json  # Combined results
│   ├── results_{mode}.json  # Per-mode results (for resume)
│   ├── scores_per_prompt.csv  # Per-prompt scores
│   └── summary.json      # Aggregate stats
└── run_log.txt           # Execution log
```
