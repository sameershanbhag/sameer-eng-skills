# The HTML page

One file. No network. It has to open from a USB stick on a plane and still look right.

- No CDN, no Mermaid, no external fonts, no analytics, no `fetch`.
- Diagrams are inline `<svg>`, written by hand.
- System font stack only.
- Works in light and dark.

## Skeleton

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>payments-api</title>
<style>/* tokens, then layout */</style>
</head>
<body>
<main>
  <header>
    <h1>payments-api</h1>
    <p class="sub">Read from the code on 2026-12-14. Commit a1b2c3d.</p>
  </header>
  <section id="tldr">...</section>
  <section id="stack">...</section>
  <section id="prereqs">...</section>
  <section id="architecture">...</section>
  <section id="setup">...</section>
  <section id="gaps">...</section>
</main>
</body>
</html>
```

The subtitle carries the date and the commit the explanation was read from. Without it, nobody knows how stale the page is six months later.

## Theming

Define the full light palette on bare `:root`. Redefine only what changes under dark. Give `body` an explicit background, never a transparent one.

```css
:root {
  --bg: #fdfdfc;
  --panel: #f6f6f4;
  --text: #1a1a18;
  --muted: #6b6b63;
  --line: #d8d8d2;
  --accent: #2f5d8a;
  --code-bg: #f0f0ec;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #16161a;
    --panel: #1e1e23;
    --text: #e8e8e4;
    --muted: #9a9a92;
    --line: #32323a;
    --accent: #7aa8d4;
    --code-bg: #22222a;
  }
}
body { background: var(--bg); color: var(--text); }
```

Never give a color its only definition inside the media block. Light has to work with the media query stripped out.

## Type and layout

```css
body {
  font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  line-height: 1.6;
  margin: 0;
}
main { max-width: 56rem; margin: 0 auto; padding: 2.5rem 1.25rem 6rem; }
code, pre {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  background: var(--code-bg);
}
pre { padding: 1rem; border-radius: 6px; overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
```

Anything wide gets its own `overflow-x: auto` wrapper: tables, `pre` blocks, and the SVG. The page body must never scroll sideways.

Prerequisites render as two clearly separate blocks under one heading. Do not merge them into a single list.

## The diagram

### Shape vocabulary

Keep it fixed across every page, so a reader learns it once.

| Shape | Means |
| --- | --- |
| Rectangle, square corners | A service or process you own |
| Rectangle, rounded corners | A client or entry point (browser, mobile, CLI) |
| Cylinder | A datastore |
| Parallelogram | A queue or topic |
| Dashed border | Third party, outside your control |
| Solid arrow | A synchronous call |
| Dashed arrow | An async message or event |

Label every arrow with the protocol or the payload: `HTTP`, `gRPC`, `SQL`, `publish order.created`. An unlabelled arrow says almost nothing.

### Mechanics

Use `viewBox` with no fixed `width` or `height`, so the diagram scales with the column:

```html
<div class="diagram">
  <svg viewBox="0 0 720 420" role="img" aria-labelledby="d-title">
    <title id="d-title">Request path from client to database</title>
    ...
  </svg>
</div>
```

```css
.diagram { overflow-x: auto; margin: 1.5rem 0; }
.diagram svg { width: 100%; height: auto; min-width: 32rem; }
```

Theme the SVG with the same tokens, so it follows light and dark:

```html
<rect x="40" y="40" width="150" height="56" rx="2"
      fill="var(--panel)" stroke="var(--line)" stroke-width="1.5"/>
<text x="115" y="74" text-anchor="middle"
      font-size="13" fill="var(--text)">api-gateway</text>
```

Never hardcode `#000` or `#fff` in the SVG. A black stroke disappears on a dark background.

Define one arrowhead and reuse it:

```html
<defs>
  <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5"
          markerWidth="6" markerHeight="6" orient="auto-start-reverse">
    <path d="M 0 0 L 10 5 L 0 10 z" fill="var(--muted)"/>
  </marker>
</defs>
<line x1="190" y1="68" x2="280" y2="68"
      stroke="var(--muted)" stroke-width="1.5" marker-end="url(#arrow)"/>
```

### Layout discipline

- Flow one direction. Top to bottom, or left to right. Not both.
- Lay boxes out on a grid. Pick a column width and a row height and stick to them, so edges line up and arrows stay straight.
- `text-anchor="middle"` with x at the box centre, y at centre plus about a third of the font size.
- Keep labels short enough to fit. Measure roughly 0.6em per character at the font size you chose; if it does not fit, shorten the label rather than shrinking the text below 11px.
- Crossing lines mean the layout is wrong. Reorder the boxes.
- Past about 12 boxes, stop. Draw the top level, then a second diagram for the part that matters.

### What goes on it

Only what you found in the code. Every box maps to a real directory, service, or dependency, and every arrow to a real call you can point at. A speculative component is worse than an incomplete diagram, because the reader cannot tell which is which.

If something is genuinely uncertain, mark it and say so in the prose. Do not draw it as if it were confirmed.
