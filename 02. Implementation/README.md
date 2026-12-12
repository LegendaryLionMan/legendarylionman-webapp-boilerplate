# Implementation Map

This stage folder documents how the production code is organized while keeping Python packages and web assets at standard, space-free repository roots so `pyproject.toml`, `pip install -e .`, `pytest`, and local dev servers work smoothly across OSes and CI.

## Source Roots

| Path | Role | Key Entry Points |
| :--- | :--- | :--- |
| [`src/webapp_starter/`](../src/webapp_starter/) | Production Python package | [`paths.py`](../src/webapp_starter/paths.py), [`bundler.py`](../src/webapp_starter/bundler.py), [`cli.py`](../src/webapp_starter/cli.py), optional [`mmx.py`](../src/webapp_starter/mmx.py) |
| [`site/`](../site/) | Zero-build cross-device frontend | [`index.html`](../site/index.html), [`styles.css`](../site/styles.css), [`app.js`](../site/app.js), [`manifest.webmanifest`](../site/manifest.webmanifest), [`sw.js`](../site/sw.js), [`icons/`](../site/icons/) |
| [`tools/`](../tools/) | Repo automation, branding & verification | [`bootstrap.py`](../tools/bootstrap.py), [`render_branding.py`](../tools/render_branding.py), [`render_icons.py`](../tools/render_icons.py), [`qa_capture.py`](../tools/qa_capture.py), [`security_audit.py`](../tools/security_audit.py), [`install_harness_rules.py`](../tools/install_harness_rules.py) |
| [`dist/`](../dist/) *(gitignored)* | Compiled autonomous offline HTML output | `dist/webapp-starter-standalone.html` |

## Common Development Commands

```powershell
# Inspect current lifecycle stage & focus
python -m webapp_starter.cli status

# Check environment, paths, site/ health & optional MiniMax mmx 1.0.31+
python -m webapp_starter.cli doctor

# Run local-first dev server (strictly 127.0.0.1)
python -m webapp_starter.cli serve --port 8765

# Build autonomous zero-CDN offline HTML bundle
python -m webapp_starter.cli build
```

See [`MODULES.md`](MODULES.md) for core vs. optional module boundaries, and [`04. Documentation/TECHNICAL.md`](../04.%20Documentation/TECHNICAL.md) for architecture diagrams and invariants.
