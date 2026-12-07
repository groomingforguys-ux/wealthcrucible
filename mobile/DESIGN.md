# SikkaWealth Mobile — Semantic Design System (`taste-design`)

## 1. Visual Atmosphere
- **Mood:** Quiet Luxury, Institutional Direct-Demat Clarity, Indian Wealth Heritage.
- **Density:** Daily App Balanced (`5/10`) — generous vertical rhythm, hairline list dividers, zero card-itis.
- **Variance:** Asymmetric Hero Balance + Editorial Hairline Lists (`6/10`).
- **Motion:** Tactile Spring Physics (`stiffness: 420, damping: 28, mass: 0.7`, `scale(0.97)` on press), respecting `prefers-reduced-motion`.

## 2. Calibrated Color Palette
| Name | Hex | Role |
| :--- | :--- | :--- |
| Canvas White | `#FFFFFF` | Primary screen canvas |
| Warm Grouped Fill | `#F5F6F8` | Subtle inset groups & input wells |
| Deep Forest | `#142010` | Primary dark surface & primary CTA fill |
| Ink Primary | `#111815` | High-contrast primary text & tabular numbers |
| Ink Secondary | `#5A655D` | Supporting labels & captions |
| Emerald Gain | `#0B8A5E` | Positive returns, active allocations, verified states |
| Copper / Amber Action | `#B45309` | Action-required alerts, drift warnings, benchmark line |
| Hairline Divider | `#ECEEF2` | 1px list & section separators |

## 3. Typography & Numeric Discipline
- **Display / Brand:** `Newsreader` (serif) for editorial moments and brand voice.
- **UI & Numbers:** `Sora` / system sans with mandatory `tabular-nums` (`TABULAR_NUMS`) on all rupee amounts, percentages, XIRR, and share counts.
- **Never:** All-caps tracked eyebrows, middle-dot-joined metadata strings, or pill-shaped status bubbles.

## 4. Component & Accessibility Floor
- **Touch Targets:** Minimum `44px` height on all primary/secondary buttons and list rows.
- **Accessibility:** Explicit `accessibilityRole` and `accessibilityLabel` on all interactive controls.
- **Token Purity:** No raw hex strings inside component stylesheets; all colors flow through `src/theme/tokens.ts`.
