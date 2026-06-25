# TUI Rendering Overflow — Glamour Viewport Width Trap

## The Bug

Content rendered inside a Bubbletea viewport overflows the right border. Characters at the end of each line are clipped.

## Root Cause Pattern

When using `glamour` (Go markdown renderer) inside a Bubbletea viewport, the renderer is often created once and cached (singleton pattern via `sync.Once`). The cached renderer has a hardcoded `WithWordWrap(N)` value — typically 200 chars.

The actual viewport width is much narrower (~80-120 chars). Glamour outputs lines up to N chars wide, but the viewport clips anything beyond its own width.

## The Fix

**Remove the cached renderer singleton.** Create a fresh glamour renderer per call with the actual viewport width as the word-wrap parameter:

```go
// ❌ BROKEN: Cached renderer with fixed width
var renderer *glamour.TermRenderer
var once sync.Once

func getRenderer() *glamour.TermRenderer {
    once.Do(func() {
        r, _ := glamour.NewTermRenderer(
            glamour.WithStandardStyle("dark"),
            glamour.WithWordWrap(200), // WRONG: ignores actual terminal width
        )
        renderer = r
    })
    return renderer
}

// ✅ FIXED: Per-call renderer with actual width
func renderMarkdown(content string, width int) string {
    r, err := glamour.NewTermRenderer(
        glamour.WithStandardStyle("dark"),
        glamour.WithWordWrap(width), // CORRECT: matches viewport
    )
    if err != nil {
        return wrapText(content, width)
    }
    out, err := r.Render(content)
    // ...
}
```

## Why the Cached Pattern Breaks

- The viewport width can change (terminal resize, `WindowSizeMsg`)
- The cached renderer's word-wrap is frozen at creation time
- Glamour renderer creation is lightweight — the perf cost of per-call creation is negligible
- The caching optimization is premature and causes the overflow bug

## Verification

Check if your codebase has this pattern:

```bash
grep -r "WithWordWrap" --include="*.go" .
grep -r "sync.Once" --include="*.go" .  # then check if glamour renderer uses it
```

## Affected Patterns

- Any Bubbletea TUI using glamour for markdown display
- Any cached third-party renderer whose width depends on mutable viewport state
- Any hardcoded width value in a renderer that serves a resizable viewport
