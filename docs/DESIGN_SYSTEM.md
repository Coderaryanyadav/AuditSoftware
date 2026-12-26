# SENTINEL RBIA — Design System (`MASTER.md`)

**Domain**: Small Finance Bank (SFB) Risk-Based Internal Audit (RBIA) & Board Governance  
**Style**: High-Density Institutional Banking GRC (Crisp Flat Surfaces, Semantic Risk Coding)

## 1. Color Tokens
| Role | Hex | Usage |
| :--- | :--- | :--- |
| Canvas | `#F5F7FA` | Main workspace background |
| Surface | `#FFFFFF` | Cards, tables, header bars, modals |
| Border | `#E5E9F0` | Subtle 1px structural dividers |
| Sidebar | `#0F1E33` | Left navigation rail & primary dark action buttons |
| Sidebar Active | `#1E324B` | Active nav item & button hover |
| Ink Primary | `#0F172A` | Headings, table primaries, KPI numbers |
| Ink Secondary | `#475569` | Labels, metadata, helper text |
| Semantic PPTX | `#EA580C` | PowerPoint export action |
| Semantic DOCX | `#1D4ED8` | Word export action |
| Risk High (`H`) | Rose (`#FFE4E6` / `#9F1239`) | High severity / Cell C / P1–P3 |
| Risk Medium (`M`) | Amber (`#FEF3C7` / `#92400E`) | Medium severity / Cell A, E, I |
| Risk Low (`L`) | Emerald (`#D1FAE5` / `#065F46`) | Low severity / Cell G |

## 2. Typography Pairing
- **UI Sans**: `Inter` (`next/font/google`, weights 400, 500, 600, 700)
- **Data Mono**: `JetBrains Mono` (`next/font/google`, weights 400, 500, 600, 700) with `tabular-nums`
- **Rule**: Every `CHAR(18)` ID, numeric score (`2.65`, `100.00`), percentage, and timestamp uses monospace + `tabular-nums`.

## 3. Shared Component Primitives (`/frontend/src/components/ui/`)
- `PageHeader` — `rounded-xl` white header bar (`px-5 py-4`, border `#E5E9F0`, shadow-sm) with title, optional monospace suffix, subtitle, and right-aligned action slots.
- `RatingBadge` — strictly 3-level `H` / `M` / `L` semantic pill badges (zero `"Critical"` tier).
- `EmptyState` — crisp zero-data card with minimal SVG icon, message, and optional CTA.
- `IdBadge` — prefix-tinted copyable 18-char ID chip.

## 4. Anti-Patterns (Strictly Banned)
- No emojis in headers, nav, or buttons.
- No neon/purple/multi-stop marketing gradients or glassmorphism blur cards.
- No hardcoded mock/demo records or simulated inbox drawers.
- No `"Critical"` severity tier anywhere (strictly `H`, `M`, `L`).
