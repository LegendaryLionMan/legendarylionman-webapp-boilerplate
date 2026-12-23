---
name: webapp-mobile-tablet-ux
description: >-
  Maintain responsive three-pane interfaces, accessible WebAssembly-driven UI,
  zero-FOUC themes, keyboard shortcuts, print support, installable PWAs and
  standalone offline HTML.
---

# Mobile, tablet and desktop UI

## 1. Breakpoints

| Width | Navigation and layout |
| --- | --- |
| 360–767 px | Mobile bottom dock, safe-area padding and stacked cards |
| 768–1023 px | Header tabs, two-column hero metrics and inspector drawer |
| 1024–1199 px | Collapsible 240 px left rail, two-column workspace and inspector drawer |
| 1200 px and up | Left rail, fluid center and sticky 296 px docked inspector |

Ensure 0 px horizontal overflow. All primary interactive targets must measure at least 44×44 px. Use CSS custom properties, min-width: 0, flexible sizing, system fonts and local assets.

## 2. Interaction and accessibility

Implement behavior in web/app.rs through browser primitives in site/app.js.

- Respect the three curated :root[data-theme] palettes and synchronize the theme-color metadata, localStorage and selected state. Boot the saved theme before first paint.
- Keep skip navigation, semantic landmarks, heading hierarchy, visible focus, contrast of at least 4.5:1 for normal text, and reading-mode metadata (theme-color, color-scheme, supported-color-schemes).
- Preserve 1/2/3 view shortcuts, T for theme, [ for the desktop rail, ? for help and Escape for dismissal. Ignore navigation shortcuts while typing.
- Native dialog: trap Tab/Shift+Tab, isolate page shortcuts, close on backdrop click and return focus to opener or main-workspace.
- Inspector drawer: closed drawer is inert below 1200 px. Opening sets ARIA, backdrop, focus, outside inertness and scroll lock together. Restore focus when closed and reconcile state when crossing the desktop breakpoint.
- Escape closes only the highest open layer, dialog then drawer then toast.
- Tabs use roving tabindex, arrow, Home and End navigation. Skip invisible tabs, including MiniMax views in non-AI mode.
- Preserve reduced motion, increased contrast and print media. Keep decorative SVGs aria-hidden and label meaningful images.

## 3. Offline and installable app

- The Rust build produces autonomous HTML with embedded WebAssembly, CSS and assets. Avoid external HTTP resources and webfont imports.
- Keep manifest, icon links and worker registration inside PWA-BEGIN/PWA-END regions so standalone HTML strips them.
- Use relative manifest start_url and scope for subpaths. Include 192/512 PNG icons, maskable 512 and Apple touch icon.
- Keep PWA cache names scoped by app slug and registration scope. Cache the shell, use cache-first images and network-first other same-scope resources. Increase VERSION in site/sw.js after changes to the shell.
- Serve only on 127.0.0.1 during development. Verify offline standalone and installable PWA separately with the Rust build and QA commands.

Run cargo run --locked -- qa --capture after UI changes, inspect captures visually and test both AI modes.
