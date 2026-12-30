# Headless Blender 5.4 — Low-Token Claude Guide

NEVER scan `source/` C++ trees or write raw `blender -b --python` directly (verbose logs waste tokens).

## Fast Low-Token Workflow
```bash
blender-run --assets "cargo ship" --type model3d   # Search 17,200+ ready CC0 3D models & SFX/music
blender-run --check scene.py                       # Syntax + missing camera/lights/texture check (no render)
blender-run --preview scene.py                     # Fast 320x180 4-spp render + auto blender-qa check
blender-run --scene-info scene.blend               # 1-line JSON summary of objects/lights/frames
blender-qa out.mp4                                 # Catch black, blown-out, empty, or frozen frames
blender-run scene.py                               # Full render (prints <=12 lines; full log: /tmp/blender_run.log)
```

## MCP Server (Lowest Token Usage)
```bash
claude mcp add --scope user venoxal-blender -- blender-mcp
```
Tools: `blender_version`, `blender_check`, `blender_preview`, `blender_qa`, `asset_search`.

## Blender 5.4 Python API Rules (No Trial-and-Error)
- **EEVEE**: `scene.render.engine = 'BLENDER_EEVEE'` (NOT `'BLENDER_EEVEE_NEXT'`).
- **Cycles CPU**: `scene.render.engine = 'CYCLES'`, `scene.cycles.device = 'CPU'`, `scene.cycles.use_denoising = True`.
- **Compositor**: `scene.compositing_node_group` (NOT `scene.node_tree` or `use_nodes` alone).
- **Principled BSDF**: use `'Specular IOR Level'`, `'Coat Weight'`, `'Subsurface Weight'`.
- **Headless Python (`bpy`)**: `$BLENDER_PYTHON` (`~/.venoxal/bpyenv/bin/python`).
- **Prefer ready `.glb` imports** (`bpy.ops.import_scene.gltf(filepath=...)`) from `../Venoxal-3d-library/assets/models/`.
