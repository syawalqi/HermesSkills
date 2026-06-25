# Check-Modifies-State Bug Pattern

## The Pattern

A value is checked by function A, which *silently modifies* the value as a side effect. Function B then examines the (now-modified) value and fails to match. The developer reads code top-to-bottom and expects B to see the original value — but A already changed it.

## Anatomy

```
variable = "X"                     // expected input for both A and B
check A(variable) → true           // A reads variable, but also:
  variable = variable + ", Y"      // ★ SIDE EFFECT — variable is now "X, Y"
check B(variable) → false          // B looks for "X" but sees "X, Y"
                                   // BUG: B can never match
```

## Concrete Instance

From `pipeline.go` in ARAHIN (June 2026):

```go
// Step 1: Check if name is a vague/query term
if isVague(name) {                          // isVague("masjid agung kauman") → true
    // ... POI search ...
    name = name + ", Jakarta"              // ★ name is now "masjid agung kauman, Jakarta"
}

// Step 2: Check city context (Yogyakarta/Jakarta)
geoName := name                             // geoName = "masjid agung kauman, Jakarta"
nameLower := strings.ToLower(name)          // nameLower = "masjid agung kauman, jakarta"

// This check was SUPPOSED to match "masjid agung kauman" → knownJogja → ", Yogyakarta"
// But nameLower contains "jakarta" so `!strings.Contains(nameLower, "jakarta")` is FALSE
// → entire block skipped → no city context added → geocoded to wrong city
if !strings.Contains(nameLower, "jakarta") && ... {
    if knownJogja[nameLower] {              // This never fires
        geoName = name + ", Yogyakarta"
    }
}
```

## Why It's Hard to Spot

1. **Local mutation** — `name` is a local variable, so you assume it's stable within its scope
2. **Conditional mutation** — only happens when `isVague()` returns true for certain values
3. **Semantic mismatch** — `isVague()` sounds like a pure query function (read-only), but it actually triggers a mutation pathway
4. **Distance** — the mutation is 10-20 lines above the check that breaks, so you don't visually connect them
5. **Logically separate concerns** — "is this a vague term?" and "does this belong to a known city?" are independent questions, but the implementation couples them

## Detection Techniques

### 1. Add Debug Logging at EACH Check

Insert `log.Printf` at every point where a variable is read or written during the flow. This reveals the order of operations and which mutation happened when:

```go
log.Printf("VALUE before isVague: %q", name)
if isVague(name) {
    name = name + ", Jakarta"
    log.Printf("VALUE after isVague true: %q", name)
}
log.Printf("VALUE before city check: %q", name)
```

### 2. Trace Variable Identity, Not Just Value

When debugging, include variable identity markers (line numbers, function scope) so you can see WHERE each mutation occurs, not just what the value is.

### 3. Check for Non-Pure Functions

Any function named `is*`, `has*`, `contains*` should ideally be **pure** (read-only, no side effects). If such a function leads to a code path that modifies its argument, that's a design smell. When debugging, search for all functions called in the flow that BEGIN with `is`/`has`/`check` and verify they're actually pure.

### 4. Reproduce the Exact Value Chain

Copy the supposed input, trace it through each step by hand or in a test script:

```
Input: "masjid agung kauman"
Step 1 (isVague): "masjid agung kauman" matches vagueIndicators ["masjid"]
  → name = "masjid agung kauman, Jakarta"
Step 2 (city context): "masjid agung kauman, jakarta" contains "jakarta"
  → skip knownJogja check
→ Result: geocoded with Jakarta context → wrong city
```

### 5. Compare Output State With vs Without the Check

```
With isVague("masjid agung kauman"):
  → name becomes "masjid agung kauman, Jakarta"
  → geocode → Magelang (wrong)

Without isVague("masjid agung kauman"):
  → name stays "masjid agung kauman"
  → knownJogja → "masjid agung kauman, Yogyakarta"
  → geocode → Yogyakarta (correct)
```

## Prevention

When writing code:
1. **Don't modify function arguments** — use a separate local variable for mutated values
2. **Query functions should be pure** — `isX()` should test, not transform
3. **Check order matters** — the more specific check (known city) should come before the vaguer check (is vague)
4. **Immutable flow** — each step creates a new variable instead of mutating:
   ```go
   cityName := addCityContext(name)   // creates new "X, Yogyakarta"
   geoName := cityName                // passes clean value to geocoder
   ```

## Related Patterns

- **Guard Clause Mutations** — a guard clause that returns early is fine, but a guard clause that transforms the input and passes through is not
- **Action-at-a-Distance** — mutation at one point in the flow breaks logic at a different point
- **Heisenbug** — this bug is "stable" (always reproduces), but looks like a heisenbug because the mutation is conditional on a value check that looks harmless
