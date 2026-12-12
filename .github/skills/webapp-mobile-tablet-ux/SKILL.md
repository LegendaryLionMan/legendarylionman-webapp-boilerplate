---
name: webapp-mobile-tablet-ux
description: >-
  Design and maintain responsive Mobile, Tablet, and Desktop 3-Pane UI/UX,
  zero-FOUC theming, accessibility, Chrome Reading Mode metadata, keyboard
  shortcuts, installable PWA (manifest, service worker, icons), and zero-CDN
  autonomous offline HTML bundling in site/ and bundler.py.
  Use when modifying HTML, CSS, JS, themes, or layout structure.
---

# Mobile, Tablet & Desktop 3-Pane UI/UX Standards

Follow these non-negotiable rules whenever editing `site/` (`index.html`, `styles.css`, `app.js`) or `src/webapp_starter/bundler.py`:

## 1. Cross-Device Breakpoint Architecture

- **Mobile (`< 768px`, tested at `360×800` &amp; `390×844`)**:
  - Single-column stacked cards (`min-width: 0`) with **0px horizontal overflow**.
  - Fixed single-row `.mobile-dock` at bottom with `padding-bottom: calc(8px + env(safe-area-inset-bottom, 0px))` and `>= 44×44 px` tap targets.
- **Tablet Portrait (`768–1023px`, tested at `768×1024`)**:
  - Top header navigation tabs visible, mobile dock hidden, 2-column hero metrics, slide-over right inspector drawer.
- **Tablet Landscape (`1024–1199px`, tested at `1024×768`)**:
  - Collapsible `240px` left rail (`[` shortcut) + 2-column workspace cards + drawer inspector.
- **Desktop 3-Pane (`>= 1200px`, tested at `1280×800` &amp; `1440×900`)**:
  - Left collapsible navigation rail (`240px`) + fluid center workspace canvas + sticky right live inspector (`296px`).

## 2. Touch Targets, Themes, Keyboard & Accessibility

1. **Tap Targets**: Every interactive button, tab, dock item, chip, and input must stay **`>= 44×44 px`**.
2. **Zero-FOUC Curated Themes**: Define themes via `:root[data-theme="..."]` CSS custom properties (`midnight-gold`, `daylight-slate`, `tokyo-night`), boot theme synchronously in `<head>`, persist in `localStorage`, and update `<meta name="theme-color">` + CSS `color-scheme`.
3. **Keyboard Power**: Preserve `1`/`2`/`3` view switches, `T` theme cycle, `[` desktop rail toggle, `?` shortcuts cheatsheet modal, and `Escape` dismissal (ignoring shortcuts while typing in form inputs).
   - **Dialogs** are native `<dialog>` + `showModal()`. While one is open, no page shortcut runs, Tab and Shift+Tab wrap inside it, and closing it returns focus to the opener (or `#main-workspace` when the opener is gone). A tap outside the card closes it.
   - **Escape** closes only the uppermost layer: dialog, then drawer, then toast.
   - **Drawers** (the inspector below 1200px) are `inert` while closed. Open, they take focus and make everything outside them `inert` except their backdrop (inert elements cannot be clicked, so the tap-to-close would die), with scroll locked. A `matchMedia` change across the breakpoint resets class, backdrop, `aria-expanded`, `inert`, scroll lock and focus in one function.
   - **Tab lists** use roving `tabindex`: arrow keys, Home and End move focus and selection together, skipping tabs that are not rendered (AI views in non-AI apps). Every tab has `aria-controls`.
   - **Text contrast** is at least 4.5:1 for normal text in every theme. The browser suite measures it at 12 widths, all views, with the drawer and the dialog open.
4. **Chrome Reading Mode & A11y**: Keep `<meta name="theme-color">`, `<meta name="color-scheme" content="dark light">`, `<meta name="supported-color-schemes">`, skip-to-content link, semantic landmarks (`<header>`, `<aside>`, `<nav>`, `<main>`, `<article>`), ARIA states, `prefers-reduced-motion: reduce`, `prefers-contrast: more`, `:focus-visible`, and `@media print`.

## 3. Zero-CDN Autonomous Offline HTML Contract

- **Zero external URLs** in `site/` stylesheets, scripts, or fonts (`@import url(...)` and CDN `<script src>` are forbidden).
- `python -m webapp_starter.cli build` must emit a standalone HTML file in `dist/` that loads with **0 external network requests** and **0 console errors**.
- Keep optional MiniMax UI elements tagged with `.mmx-feature` so `html[data-mmx-enabled="false"]` hides them cleanly in non-AI projects.

## 4. Installable PWA Contract

- `site/manifest.webmanifest` uses relative `start_url`/`scope` (`./`) so the app also installs from a sub-path, `display: standalone`, and `theme_color`/`background_color` matching the default theme.
- `site/icons/` provides `192`/`512` icons with `purpose: any`, a `512` icon with `purpose: maskable` (mark inside the central 80 % safe zone), and `apple-touch-icon.png`; re-render them with `python tools/render_icons.py` after changing the brand mark.
- `site/sw.js` precaches the shell, serves images cache-first, and everything else network-first with the cache as fallback; raise `VERSION` after changing shell files. Caches are named `<slug>:<scope path>:v<VERSION>`, so apps sharing one origin (GitHub Pages) never read or delete each other's caches.
- Keep every PWA reference in `site/index.html` inside `<!-- PWA-BEGIN -->` … `<!-- PWA-END -->` blocks: `bundler.py` strips them, so the standalone offline HTML stays a single file without manifest or service worker.
- Dev servers must serve `.webmanifest` as `application/manifest+json`; installing as an app requires HTTPS or `localhost`/`127.0.0.1`.
