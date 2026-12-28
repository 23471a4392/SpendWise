# SpendWise UI Design System

## Core Palette Tokens
| Role | Palette | Example Hex |
|---|---|---|
| Primary Background | Charcoal / Deep Graphite | `#121513` |
| Secondary Background | Dark Forest Green | `#17221B` |
| Primary Accent | Emerald Green | `#10B981` |
| Secondary Accent | Muted Gold | `#D4AF37` |
| Card Surfaces | Dark Slate | `#1B201D` |
| Primary Text | Warm Cream / Light Grey | `#F4F1EA` / `#B4BEB7` |

## Strictly Prohibited
- Blue backgrounds, buttons, gradients, or text (`#0000FF`, standard blue hues)
- Pure white backgrounds or white buttons (`#FFFFFF`)

## Accessibility & Resilience
- Root React `ErrorBoundary` prevents blank screens on runtime UI errors.
- Chart palette validation is enforced in `frontend/src/utils/format.test.js`.
