<!-- project-intro:start (tools/bootstrap.py rewrites this block for the new project) -->
<p align="center">
  <img src="04.%20Documentation/header-banner.png" alt="WebApp Boilerplate — Cross-Device Web App & Optional Multimodal AI Studio Template" width="100%">
</p>

<h1 align="center">WebApp Boilerplate</h1>

<p align="center">
  A reusable, production-grade <strong>GitHub Template Repository</strong> for <strong>Mobile, Tablet, and Desktop 3-Pane</strong> zero-build web apps and optional <strong>MiniMax <code>mmx 1.0.31+</code></strong> multimodal studios — engineered to stay spotless across local PCs, cloud sessions, and every AI coding harness (Gemini/Antigravity, Claude Code, Codex, VS Code GitHub Copilot, Kilo Code, OpenCode, Hermes, and MiniMax).
</p>
<!-- project-intro:end -->

<p align="center">
  <a href="https://github.com/LegendaryLionMan/legendarylionman-webapp-boilerplate/releases/tag/v1.1.10"><img src="https://img.shields.io/badge/release-v1.1.10-f0c53c?style=for-the-badge" alt="Release v1.1.10"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-38bdf8?style=for-the-badge" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-2563eb?style=for-the-badge" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/MiniMax-Optional%20M4%20%2B%20H3-f472b6?style=for-the-badge" alt="Optional MiniMax M4 + H3">
  <img src="https://img.shields.io/badge/UI-Mobile%20%C2%B7%20Tablet%20%C2%B7%20Desktop-4ade80?style=for-the-badge" alt="Mobile, Tablet, Desktop">
</p>

<p align="center">
  <a href="#cross-device-preview">Cross-Device Preview</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="#built-with-this-boilerplate">Built with This Boilerplate</a> ·
  <a href="#boilerplate-lineage--upgrades">Boilerplate Upgrades</a> ·
  <a href="#global-harness-level-rules">Global Harness Rules</a> ·
  <a href="#technical-deep-dive">Technical Deep Dive</a> ·
  <a href="#versioning--releases">Releases</a>
</p>

---

## Cross-Device Preview

Every app instantiated from this template adapts cleanly from compact phones (`360–430 px`) and portrait/landscape tablets (`768–1024 px`) to wide **3-pane desktop studios (`1280–1440 px+`)**, with **0px horizontal overflow**, **≥ 44×44 px tap targets**, **3 curated zero-FOUC themes**, keyboard shortcuts (`1`/`2`/`3`, `T`, `[`, `?`, `Esc`), an optional **single-file autonomous offline HTML bundle**, and **installability as an app** (web app manifest, service worker, icons) with an offline-capable shell:

| Mobile Dark (`390×844`) | Mobile Light (`390×844`) | Tablet Portrait (`768×1024`) |
| :---: | :---: | :---: |
| <img src="qa_screenshots/01_mobile_dark.png" width="220" alt="Mobile Dark Workspace"> | <img src="qa_screenshots/02_mobile_light.png" width="220" alt="Mobile Light Workspace"> | <img src="qa_screenshots/03_tablet_portrait.png" width="240" alt="Tablet Portrait"> |
| **MOBILE DARK**: Midnight Gold palette, safe-area bottom dock, 0px overflow, ≥ 44×44px touch targets. | **MOBILE LIGHT**: Daylight Slate high-contrast theme synced with browser `theme-color` & `color-scheme`. | **TABLET PORTRAIT**: Top header tabs, balanced 2-column hero metrics, and slide-over live inspector. |

| Tablet Landscape · Tokyo Night (`1024×768`) | Desktop 3-Pane Studio (`1440×900`) | Autonomous Offline Bundle (`1280×800`) |
| :---: | :---: | :---: |
| <img src="qa_screenshots/04_tablet_landscape.png" width="260" alt="Tablet Landscape Tokyo Night"> | <img src="qa_screenshots/05_desktop_3pane.png" width="260" alt="Desktop 3-Pane Studio"> | <img src="qa_screenshots/06_desktop_models_offline.png" width="260" alt="Desktop Offline Models View"> |
| **TABLET LANDSCAPE**: Collapsible left rail (`[`), 2-column studio grid, and Tokyo Night theme. | **DESKTOP 3-PANE**: Left rail + fluid workspace + docked live device/state inspector & shortcuts (`?`). | **OFFLINE BUNDLE**: Single standalone HTML in `dist/` with zero external CDNs or font calls. |

---

## Quick Start

<!-- template-onboarding:start (tools/bootstrap.py rewrites this block for the new project) -->
### 1. Create a New App from This Template

Click **Use this template** on GitHub (or run `gh repo create my-studio --template LegendaryLionMan/legendarylionman-webapp-boilerplate --clone`), then initialize it in one command:

```powershell
# 1. Install editable package + QA tooling (Python 3.11+)
pip install -e ".[dev]"

# 2. Customize project name, package slug, docs & hero banner
#    (add --without-mmx if your app does not need MiniMax AI)
python tools/bootstrap.py --name "Aura Studio" --slug aura-studio --description "My cross-device studio" --render-banner

# 3. Re-install editable package under your new slug
pip install -e ".[dev]"
```

Then, once on GitHub, protect the default branch and add the **`RELEASE_TOKEN`** repository secret so every merged pull request is released automatically — step by step in [`05. Go-Live/RELEASE.md` § 0](05.%20Go-Live/RELEASE.md#0-one-time-github-setup-new-repository).
<!-- template-onboarding:end -->

### 2. Develop, Bundle & Verify Locally

Commands below are grouped by safety scope (see [`04. Documentation/WRITING-GUIDE.md`](04.%20Documentation/WRITING-GUIDE.md)):

**Read-only local checks** (safe to run anytime; inspect files without modifying app artifacts):

```powershell
python -m webapp_starter.cli status
python -m webapp_starter.cli doctor --strict
python tools/check_documentation.py
python -m pytest tests/ -q
python tools/security_audit.py
```

The documentation check also covers checkouts inside temporary folders. It skips generated output inside the project.

**Local build & asset generators** (write output only inside `dist/`, `qa_screenshots/`, or `site/icons/`):

```powershell
python -m webapp_starter.cli build
python tools/qa_capture.py
python tools/render_icons.py
```

**Local loopback preview server (`127.0.0.1`)** (serves `site/` locally without exposing your LAN):

```powershell
python -m webapp_starter.cli serve --port 8765
```

```mermaid
flowchart LR
    Site["site/ (HTML, CSS, JS, PWA)"] -->|"cli build"| Dist["dist/<slug>-standalone.html (Zero CDN, Offline)"]
    Site -->|"cli serve (127.0.0.1)"| Loop["Local Loopback Preview"]
    Site -->|"HTTPS host (Pages)"| PWA["Deployed PWA (SW + Manifest)"]
```

**Written equivalent (`site/` delivery modes):**
- **Standalone offline bundle (`cli build`)**: Inlines `styles.css`, `app.js`, and local images into one `dist/<slug>-standalone.html` file with zero external CDNs, while stripping `PWA-BEGIN`/`PWA-END` blocks.
- **Loopback preview (`cli serve`)**: Serves `site/` strictly on `127.0.0.1` for local interactive testing.
- **Deployed PWA (`site/` over HTTPS)**: Serves `manifest.webmanifest`, `sw.js`, and `icons/` so users can install the app and reopen it offline.

---

## Built with This Boilerplate

<!-- siblings:start -->
Public repositories built with or adopted into this boilerplate (registry: [`04. Documentation/PROJECTS.md`](04.%20Documentation/PROJECTS.md); private repositories are listed only with the owner's opt-in):

<table>
  <tr>
    <td width="440" align="center" valign="middle">
      <a href="https://github.com/LegendaryLionMan/pocket-fables">
        <img src="https://raw.githubusercontent.com/LegendaryLionMan/pocket-fables/main/04.%20Documentation/header-banner.png" alt="Pocket Fables banner" width="420">
      </a>
    </td>
    <td valign="middle">
      <p><strong><a href="https://github.com/LegendaryLionMan/pocket-fables">Pocket Fables</a></strong> — <code>boilerplate v1.0.1</code> · <a href="https://legendarylionman.github.io/pocket-fables/">live demo</a></p>
      <p>Offline-capable multilingual children's storybook studio (PT-PT, EN, DE) with MiniMax illustrations, per-page narration, music and video, built into single-file HTML books.</p>
    </td>
  </tr>
  <tr>
    <td width="440" align="center" valign="middle">
      <a href="https://github.com/LegendaryLionMan/ia-leiloes">
        <img src="https://raw.githubusercontent.com/LegendaryLionMan/ia-leiloes/main/04.%20Documentation/header-banner.png" alt="IA Leilões banner" width="420">
      </a>
    </td>
    <td valign="middle">
      <p><strong><a href="https://github.com/LegendaryLionMan/ia-leiloes">IA Leilões</a></strong> — <code>boilerplate v1.0.1</code> · <a href="https://legendarylionman.github.io/ia-leiloes/">live demo</a></p>
      <p>Portuguese real-estate auction dashboard with a map by municipality, search and filters, and a comparison with residential sale prices per m² (Leaflet + SQLite).</p>
    </td>
  </tr>
  <tr>
    <td width="440" align="center" valign="middle">
      <a href="https://github.com/LegendaryLionMan/grundkenntnistest-zurich">
        <img src="https://raw.githubusercontent.com/LegendaryLionMan/grundkenntnistest-zurich/main/04.%20Documentation/header-banner.png" alt="Grundkenntnistest Zürich banner" width="420">
      </a>
    </td>
    <td valign="middle">
      <p><strong><a href="https://github.com/LegendaryLionMan/grundkenntnistest-zurich">Grundkenntnistest Zürich</a></strong> — <code>adopted</code> (reference, no lineage yet) · <a href="https://legendarylionman.github.io/grundkenntnistest-zurich/">live demo</a></p>
      <p>Print-ready card game with all 350 questions of the Zurich naturalisation knowledge test, plus an installable offline quiz app (GitHub Pages and a single HTML file).</p>
    </td>
  </tr>
  <tr>
    <td width="440" align="center" valign="middle">
      <a href="https://github.com/LegendaryLionMan/sonic-sounds">
        <img src="https://raw.githubusercontent.com/LegendaryLionMan/sonic-sounds/master/docs/header-banner.png" alt="Sonic Sounds banner" width="420">
      </a>
    </td>
    <td valign="middle">
      <p><strong><a href="https://github.com/LegendaryLionMan/sonic-sounds">Sonic Sounds</a></strong> — <code>adopted</code> (reference, no lineage yet)</p>
      <p>Local-first music-album design and production studio: 3-pane workspace, persistent cassette header player, 6 themes and a MiniMax mmx pipeline (Quart + SQLite + plain JS).</p>
    </td>
  </tr>
</table>
<!-- siblings:end -->

The showcase is rendered from [`tools/siblings.json`](tools/siblings.json) with `python tools/boilerplate_upgrade.py registry --write`. Every sibling README ends with a **Related repos** section rendered from the same registry (`python tools/boilerplate_upgrade.py related --repo OWNER/NAME --dir <checkout> --write`). A weekly [`fleet-check`](.github/workflows/fleet-check.yml) run flags siblings that lag behind the latest release or whose section is missing or out of date.

---

## Boilerplate Lineage & Upgrades

Every derived project records the boilerplate version and commit it was created from in `project-status.json` (`boilerplate` block, written by `tools/bootstrap.py`). When a bug fix or enhancement lands here, each sibling can see what changed and pull it in on a branch, without touching its own app code, docs or branding:

```powershell
# Compare the recorded boilerplate version with the latest GitHub release
python tools/boilerplate_upgrade.py version

# Read the CHANGELOG entries and "Upgrade notes for derived projects" since your version
python tools/boilerplate_upgrade.py upgrade --check

# Preview the changed files by category (managed / merge / project-owned)
python tools/boilerplate_upgrade.py upgrade --plan

# Merge managed + merge files on a new branch (renamed to your package automatically)
python tools/boilerplate_upgrade.py upgrade --apply

# Live status of every registered sibling (lineage, release, CI, protection, Pages)
python tools/boilerplate_upgrade.py fleet --markdown
```

Projects created before lineage tracking record a baseline with `python tools/boilerplate_upgrade.py adopt --version 1.0.1`. See [`04. Documentation/BOILERPLATE-UPGRADES.md`](04.%20Documentation/BOILERPLATE-UPGRADES.md) for the contract shared with the [M5Stack StopWatch Boilerplate](https://github.com/LegendaryLionMan/legendarylionman-m5stack-stopwatch-boilerplate).

---

## Global Harness-Level Rules

Apply your core project standards (template-first kickoff, multi-agent tidy repo hygiene, Mobile/Tablet/Desktop UX, optional MiniMax `mmx 1.0.31+` policy, clear docs, verification loop, doc-sync, and SemVer release gates) across **all** AI harnesses on any machine with one non-destructive command.

> [!WARNING]
> Always run `--dry-run` before installing so you can verify which user-home harness config files will change.

```powershell
# Read-only preview (changes nothing on disk)
python tools/install_harness_rules.py --dry-run
python tools/install_harness_rules.py --check

# Write delimited rules blocks to local harness config files
python tools/install_harness_rules.py
```

Updates `~/.gemini/GEMINI.md` (Antigravity / Gemini), `~/.claude/CLAUDE.md` (Claude Code), `~/.codex/AGENTS.md` (Codex), `~/.config/opencode/AGENTS.md` (OpenCode), and `~/.kilocode/rules/legendarylionman-standards.md` (Kilo Code) without overwriting existing personal notes (pass `--include-hermes` to opt into `~/.hermes/SOUL.md`).

---

## Technical Deep Dive

<details>
<summary><strong>1. Architecture, Harness-Agnostic Governance &amp; Agent Skills</strong></summary>

See [`AGENTS.md`](AGENTS.md), [`project-status.json`](project-status.json), [`04. Documentation/STRUCTURE-POLICY.md`](04.%20Documentation/STRUCTURE-POLICY.md), [`04. Documentation/TECHNICAL.md`](04.%20Documentation/TECHNICAL.md), and [`04. Documentation/USER_MANUAL.md`](04.%20Documentation/USER_MANUAL.md) for full invariants and workflows.

| Layer | Files | Purpose |
| :--- | :--- | :--- |
| **Lifecycle Stages (`00`–`05`)** | [`project-status.json`](project-status.json), [`00. Requirements/`](00.%20Requirements/REQUIREMENTS.md), [`01. Planning/`](01.%20Planning/PLAN.md), [`02. Implementation/`](02.%20Implementation/README.md), [`03. Testing/`](03.%20Testing/TESTING.md), [`04. Documentation/`](04.%20Documentation/TECHNICAL.md), [`05. Go-Live/`](05.%20Go-Live/RELEASE.md) | End-to-end project stages: requirements, plans/ideas, module map, testing &amp; bug log, docs, and go-live release checklist |
| **Multi-Harness Guides** | [`AGENTS.md`](AGENTS.md), [`CLAUDE.md`](CLAUDE.md), [`GEMINI.md`](GEMINI.md), [`.github/copilot-instructions.md`](.github/copilot-instructions.md) | Single canonical rulebook (`AGENTS.md`) + thin pointers for Claude, Gemini, Copilot, Codex, OpenCode, Kilo Code &amp; Hermes |
| **Structure &amp; Global Rules** | [`04. Documentation/STRUCTURE-POLICY.md`](04.%20Documentation/STRUCTURE-POLICY.md), [`04. Documentation/HARNESS-RULES.md`](04.%20Documentation/HARNESS-RULES.md), [`04. Documentation/SKILLS.md`](04.%20Documentation/SKILLS.md) | Multi-agent root-tidiness rules (`AP1–AP6`), skill routing &amp; global harness standards source |
| **Python Core** | [`src/webapp_starter/paths.py`](src/webapp_starter/paths.py), [`bundler.py`](src/webapp_starter/bundler.py), [`cli.py`](src/webapp_starter/cli.py) | Portable path discovery, zero-CDN offline HTML bundler, `status`/`doctor`/`models`/`build`/`serve` CLI |
| **Optional Multimodal AI** | [`src/webapp_starter/mmx.py`](src/webapp_starter/mmx.py) | Optional MiniMax `mmx 1.0.31+` client (`M4`, `H3-Image`, `H3`, `speech-2.8-hd`, `asr-1.0`, `VLM`, `music-3.0`) |
| **Zero-Build Web App** | [`site/index.html`](site/index.html), [`styles.css`](site/styles.css), [`app.js`](site/app.js), [`manifest.webmanifest`](site/manifest.webmanifest), [`sw.js`](site/sw.js), [`icons/`](site/icons/) | Mobile, Tablet &amp; Desktop 3-pane studio, 3 zero-FOUC themes, shortcuts, Chrome Reading Mode, installable PWA with offline shell |
| **Automation &amp; QA** | [`tools/bootstrap.py`](tools/bootstrap.py), [`render_branding.py`](tools/render_branding.py), [`render_icons.py`](tools/render_icons.py), [`qa_capture.py`](tools/qa_capture.py), [`security_audit.py`](tools/security_audit.py), [`install_harness_rules.py`](tools/install_harness_rules.py) | One-command project init, `1120×360 @ 2x` hero banner, PWA icons, 6-shot Playwright QA, secret/path scan &amp; global harness sync |

#### Included Agent Skills (Synced in `.agents/skills/` &amp; `.github/skills/`)

- [`webapp-bootstrap`](.agents/skills/webapp-bootstrap/SKILL.md) — Instantiate &amp; customize a new project (`tools/bootstrap.py` + `tools/render_branding.py`)
- [`webapp-mmx-multimodal`](.agents/skills/webapp-mmx-multimodal/SKILL.md) — Optional MiniMax `mmx 1.0.31+` pinned model policy &amp; Windows CLI rules
- [`webapp-mobile-tablet-ux`](.agents/skills/webapp-mobile-tablet-ux/SKILL.md) — Mobile, Tablet &amp; Desktop 3-Pane UX, themes, accessibility &amp; offline HTML rules
- [`webapp-qa-validation`](.agents/skills/webapp-qa-validation/SKILL.md) — Mandatory `pytest`, `qa_capture.py`, `security_audit.py` &amp; live browser inspection loop
- [`maintain-project-docs`](.agents/skills/maintain-project-docs/SKILL.md) — Automatic doc-sync, multi-agent tidy handoff &amp; SemVer GitHub Release gate

</details>

<details>
<summary><strong>2. Optional MiniMax <code>mmx 1.0.31+</code> Multimodal Model Matrix</strong></summary>

MiniMax is **strictly optional**: core apps run, test, bundle, and pass CI with zero AI dependencies (`cli doctor --strict` exits `0` even if `mmx` is absent; pass `--require-mmx` when an AI app requires a supported `mmx` 1.0.31+). Whenever MiniMax is enabled, route all calls through `src/webapp_starter/mmx.py`:

| Modality | Pinned Default | Fallback / Policy | Key Notes |
| :--- | :--- | :--- | :--- |
| **Text &amp; Reasoning** | `MiniMax-M4` | `MiniMax-M3.1-Flash` fast option | Never combine `--quiet` with `--output json`; use bare `%TEMP%` `--messages-file` for long prompts |
| **Image Generation** | `MiniMax-H3-Image` | `image-01` fallback | Use `--aspect-ratio`, `--area 2K`, `--out`, and 1–16 `--image` character/style references |
| **Video Generation** | `MiniMax-H3` | `MiniMax-Hailuo-2.3` legacy | 4–15s clips (`--resolution 768P`/`2K`, `--ratio 16:9`); preflight `quota_show()` first |
| **Speech (TTS)** | `speech-2.8-hd` | `speech-2.8-turbo` option | Includes `speech_synthesize_direct()` (`t2a_v2` HTTPS) avoiding Windows CLI truncation |
| **Speech ASR** | `asr-1.0` | — | `--response-format verbose_json --timestamp-level word` for read-along/lyric alignment |
| **Visual QA** | `MiniMax-VLM` | — | `mmx vision describe` for automated screenshot &amp; artwork checks |
| **Music** | `music-3.0` | Blocks `music-2.6` &amp; older | Open-weights `MiniMax-Music3` via `WEBAPP_STARTER_MUSIC_API_URL` |

</details>

---

## Versioning & Releases

This project follows [Semantic Versioning](https://semver.org/) (`vMAJOR.MINOR.PATCH`) via Git tags and [GitHub Releases](https://github.com/LegendaryLionMan/legendarylionman-webapp-boilerplate/releases).

- Current release: **[`v1.1.10`](https://github.com/LegendaryLionMan/legendarylionman-webapp-boilerplate/releases/tag/v1.1.10)** — see [`CHANGELOG.md`](CHANGELOG.md) for complete release notes.

## License

Licensed under the [MIT License](LICENSE).
