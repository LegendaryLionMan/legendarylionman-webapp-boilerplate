# Ideas and experiments

## Choosing the right scope for a derived app

| Profile | Benefits | Trade-off | When to choose it |
| :--- | :--- | :--- | :--- |
| **Pure zero-build web app (`--without-mmx`)** | Instant local server, offline single-file HTML export, zero external API keys or AI dependencies. | Manual work if you later add LLM/media endpoints. | Utilities, calculators, offline readers, dashboards, study apps, and local tools. |
| **Multimodal AI studio (default with `mmx.py`)** | Pinned MiniMax `M4` / `H3-Image` / `H3` / `speech-2.8-hd` / `asr-1.0` / `VLM` / `music-3.0` client with Windows safeguards and quota helpers. | Requires MiniMax credentials for live AI calls (still mocked in unit tests). | Storybooks, voice/music studios, image/video workflows, and interactive AI labs. |

## Experiments worth evaluating

| Idea | First experiment | Evidence required before promoting into the template |
| :--- | :--- | :--- |
| **Local API bridge (`cli serve --api`)** | Add an opt-in loopback JSON endpoint in `cli.py` for projects that need local file persistence or Python backend actions from `site/`. | Reused across at least two derived apps without complicating pure static apps. |
| **PWA manifest & Service Worker opt-in** | Generate an optional offline-cached manifest alongside the single-file `dist/` bundle for mobile home-screen installs. | Confirmed clean offline behavior on iOS Safari and Android Chrome without breaking `strict_offline` bundling. |
| **Pre-push branch guard hook (`.githooks/pre-push`)** | Offer an opt-in local hook preventing accidental direct pushes to `main` on multi-computer workflows. | Proven helpful across Windows and Linux clones without breaking solo quick-patch flows. |
| **Automated visual diff baseline** | Compare `qa_screenshots/*.png` pixel hashes or perceptual diffs in CI to catch subtle layout regressions. | Stable cross-OS font rendering with low false-positive rate. |
