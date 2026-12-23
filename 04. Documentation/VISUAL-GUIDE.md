# Visual & Accessibility Guide

Use this guide whenever you add diagrams, screenshots, icons, inline SVGs, or offline HTML views (`TPL-008`).

---

## 1. Diagram + Written Equivalent Rule

Every Mermaid diagram or structural illustration **must** sit next to a written equivalent (numbered steps, a summary table, or concise bullets) in the same section. Screen readers, plain-text diffs, and PDF exports must carry the exact same information without relying on rendered pixels.

---

## 2. Images, SVGs, and Screenshots

| Visual Element | Accessibility Requirement | Verification |
| :--- | :--- | :--- |
| Markdown / HTML `<img>` | Non-empty, descriptive `alt` text explaining the state shown | `cargo run --locked -- audit` |
| Informative inline `<svg>` | `aria-label`, `aria-labelledby`, inner `<title>`, or enclosing `<figcaption>` | `cargo run --locked -- audit` |
| Decorative inline `<svg>` | `aria-hidden="true"` (on `<svg>` or an enclosing wrapper) | `cargo run --locked -- audit` |
| Header banner (`2240×720`) | Transparent corners outside the rounded card | `cargo run --locked -- branding` |
| 6-shot `qa_screenshots/` | Generated deterministically across Mobile, Tablet, Desktop, and Offline views | `cargo run --locked -- qa --capture` |

---

## 3. Cross-Device & Zero-CDN Offline Rules

- **Mobile (`360–767px`)**, **Tablet (`768–1023px`)**, and **Desktop 3-Pane (`>= 1024px / 1200px+`)**: maintain `0px` horizontal overflow and `>= 44×44 px` tap targets on primary interactive controls.
- **Zero external CDNs in `site/` and `dist/`**: never load remote scripts, fonts, or stylesheets in offline HTML (`cli build` fails on external dependencies, and browser QA checks for external requests).
- **Accessible contrast & motion**: support `:root[data-theme="..."]` themes with zero-FOUC boot, `>= 4.5:1` text contrast, keyboard navigation, and `prefers-reduced-motion`.
