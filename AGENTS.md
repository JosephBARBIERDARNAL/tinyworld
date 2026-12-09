# tinyworld

A separate Python package and Git repository for procedural pixel art and animation. Afterward uses it to create reproducible game assets. The public API is drawing functions (`Canvas` + `Material` + `Style`) and poses (`Timeline` or a Python callback), rendered by `Animation`.

- Feel free to fix bugs and add features here when useful for Afterward. Keep the API convenient, general-purpose and independent of that game.
- Preserve concurrent changes. Keep commits in this repository separate from Afterward; use the configured user's identity, without AI attribution. Do not push unless asked.
- Keep asset creation, export, preview and verification Python-only. Do not add a CLI or command-line entry points.
- Keep README documentation concise and focused on end usage, with runnable quick starts. Put development instructions here.
- Use uv. Run `just check`, `just test` and `just build` from this repository. Unit tests must work without an Afterward checkout on macOS, Linux, Windows and Python 3.11/3.15.
- Preserve pixel-center rasterization, palette quantization, outlines, rim lighting, emissive masks and frame timing. Test behavior and pixel parity when changing rendering.
- Afterward’s production recipes now live in `../art/` and use tinyworld directly. Do not restore its removed `scripts/*_concepts/` renderer. The independent robot examples here use the public API; their golden hashes came from the original renderer and committed sheets, not from tinyworld.
- For current Afterward, use `art.verify.verify_frames()` and `art.verify.verify_exports(output)` from its root environment; see its `AGENTS.md`. The `tools.verify_robots` and `tools.verify_afterward` adapters here compare historical Afterward revisions that still contain `scripts/*_concepts/`; keep them outside the production asset workflow.
- Do not regenerate golden hashes just to make a regression pass. Inspect previews when changing drawing or playback; keep generated previews outside version control.
