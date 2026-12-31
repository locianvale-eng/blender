# Headless Blender 5.4 — Low-Token Claude & Antigravity Studio

NEVER scan `source/` C++ trees or write raw `blender -b --python` directly (verbose logs waste tokens).

## Fast Low-Token Workflow (70%+ Less Token Usage)
```bash
blender-run --assets "cargo ship" --type model3d       # Search 17,200+ ready CC0 3D models & SFX/music
blender-gen sdf --preset twisted_torus --out mesh.stl  # Generate organic/boolean SDF mesh (fogleman/sdf)
blender-gen cad --preset arch_bridge --out bridge.glb  # Generate parametric CAD GLB (build123d)
blender-gen awesome "ocean"                            # Search curated awesome-blender add-ons & tools
blender-run --check scene.py                           # Syntax + missing camera/lights/texture check (no render)
blender-run --preview scene.py                         # Fast 320x180 4-spp render + auto blender-qa check
blender-run --scene-info scene.blend                   # 1-line JSON summary of objects/lights/frames
blender-qa out.mp4                                     # Catch black, blown-out, empty, or frozen frames
blender-run scene.py                                   # Full render (prints <=12 lines; full log: /tmp/blender_run.log)
```

## Installed Skill Packs & MCP Servers (`.mcp.json` + `.agents/skills/`)
- **95 Specialist Blender Skills** (`arjun988/blender-skills` + `blender-low-token` in `.agents/skills/` & `.claude/skills/`)
- **Local MCP (`venoxal-blender` via `blender-mcp`)**: `blender_version`, `blender_check`, `blender_preview`, `blender_qa`, `asset_search`, `generate_sdf_mesh`, `generate_cad_mesh`, `awesome_search`
- **Free 3D Model MCP (`mint-free-3d`)**: `https://mcp.mint.gg/mcp` (9,000+ CC0 GLBs, animated characters, no account required)
- **Awesome Blender MCP (`awesome-blender`)**: `https://awesome-blender.vercel.app/api/mcp` + offline YAML index in `tools/claude/awesome_blender/`

## Blender 5.4 Python API Rules (No Trial-and-Error)
- **EEVEE**: `scene.render.engine = 'BLENDER_EEVEE'` (NOT `'BLENDER_EEVEE_NEXT'`).
- **Cycles CPU**: `scene.render.engine = 'CYCLES'`, `scene.cycles.device = 'CPU'`, `scene.cycles.use_denoising = True` (plus `oidnDenoise` CLI post-pass for headless builds).
- **Compositor**: `scene.compositing_node_group` (NOT `scene.node_tree` or `use_nodes` alone).
- **Principled BSDF**: use `'Specular IOR Level'`, `'Coat Weight'`, `'Subsurface Weight'`.
- **Headless Python (`bpy`)**: `$BLENDER_PYTHON` (`~/.venoxal/bpyenv/bin/python`) includes `bpy`, `sdf`, and `build123d`.
- **Prefer ready `.glb` / procedural imports**: `bpy.ops.import_scene.gltf(filepath=...)` or `bpy.ops.wm.stl_import(filepath=...)`.
