---
name: blender-low-token
description: Low-token headless Blender 5.4 & bpy workflow using blender-run, blender-qa, blender-mcp, and Venoxal-3d-library.
---

# Blender Low-Token Workflow

1. Read `CLAUDE.md` only—do not inspect `source/` or raw `catalogs/`.
2. Reuse existing `.glb` models, HDRIs, SFX, and music via `blender-run --assets "<query>"` or `asset_search` MCP tool.
3. Validate scripts first with `blender-run --check script.py`, then inspect a fast `blender-run --preview script.py` (auto-runs `blender-qa`).
4. Run full renders through `blender-run script.py` (keeps output <=15 lines; inspect `/tmp/blender_run.log` only on failure).
5. Use Blender 5.4 identifiers (`'BLENDER_EEVEE'`, `scene.compositing_node_group`, `Specular IOR Level`).
