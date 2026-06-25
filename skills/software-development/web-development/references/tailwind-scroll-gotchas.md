# Tailwind / CSS Scroll Gotchas

## The `min-h-0` Trap (most common)

### Symptoms
- A `flex-1` div with `overflow-y-auto` doesn't scroll
- The parent container grows instead, pushing content off-screen
- The page/browser doesn't show a scrollbar where one should be

### Root Cause
CSS flexbox sets `min-height: auto` on flex children by default. This means a flex item will never shrink below the height of its content — even if `overflow: auto` is set. Since `overflow: auto` only creates a scrollbar when the element is *constrained* to be smaller than its content, the combination `flex-1 + overflow-y-auto` is effectively a no-op without `min-height: 0`.

### Fix
```html
Parent (flex container):
  class="flex flex-col min-h-0"

Child (should scroll):
  class="flex-1 overflow-y-auto min-h-0"
```

Put `min-h-0` on BOTH the parent and the child to be safe. In Tailwind:

| Utility | CSS |
|---------|-----|
| `min-h-0` | `min-height: 0px` |
| `min-h-full` | `min-height: 100%` |
| `min-h-screen` | `min-height: 100vh` |

### Same for horizontal (min-w-0)
```html
<div class="flex flex-row min-w-0">
  <div class="flex-1 overflow-x-auto min-w-0">
    ...wide content...
  </div>
</div>
```

## Full-page App Layout
For a chat app / dashboard that fills the viewport:

```html
<body class="h-screen flex flex-col overflow-hidden">
  <!-- Fixed header -->
  <header class="shrink-0">...</header>

  <!-- Scrollable content -->
  <main class="flex-1 overflow-y-auto min-h-0">...</main>

  <!-- Fixed footer -->
  <footer class="shrink-0">...</footer>
</body>
```

Key points:
- `overflow-hidden` on the root container prevents the body from scrolling
- `shrink-0` on header/footer keeps them at their natural height
- `min-h-0` on the scrollable area ensures it can shrink to fit

## When `h-screen` Conflicts with Mobile Browsers
Mobile browsers handle `100vh` differently — the address bar is excluded from the calculation in some browsers. Solutions:
- Use `100dvh` (dynamic viewport height) with `h-dvh` in Tailwind 3.4+
- Pair `h-screen` with `overflow-hidden` to prevent the address bar from causing layout shifts
- Or use a fixed value via `calc(100vh - ...)` 

## Debugging Scroll Issues Checklist
1. Is the scrollable element's parent constrained? (fixed height or flex-basis)
2. Does the scrollable element have `overflow-y-auto`?
3. Does any ancestor have `min-height: auto` (default)? → Add `min-h-0`
4. Is content actually taller than the container? (check with `overflow: visible` temporarily)
5. On mobile, is `h-screen` behaving as expected with the address bar?
