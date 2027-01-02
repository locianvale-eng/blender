# Venoxal main repository: videos are made here

This repository is the main one. The other eight are connected to it and are fetched next to this folder; nothing of them is copied into git here.
NEVER scan `source/` (the C++ code of Blender) and never run `blender -b --python` directly: long logs waste tokens.

## Make a video (all commands from this folder)
```bash
npm run ready                                  # new chat, once: fetches the other repositories, installs Blender, tests all nine (about 1 minute)
# put voice and script.txt into videos/<name>/
npm run video -- videos/<name>                 # story.json + one sheet picture (look only at out/sheet-small.jpg)
npm run patch -- videos/<name>/story.json "scene 4 slower"
npm run video -- videos/<name> --make          # videos/<name>/out/video.mp4, upload text, thumbnail, credits
npm run scenes -- map.route                    # fields and example of one scene; without a name: all names
```
Scenes, fields and the 10 rules: read only `../VENOXAL-Flow-/docs/QUICK.md` (one page). Where it or a printed hint says `node scripts/<x>.mjs`, type `npm run <x> --` here; commands without a name of their own: `npm run flow -- <x> ...`, list: `npm run help`.

## Bring anything from another repository
```bash
npm run get -- "helicopter"                    # models, people, sounds, music, stories of all repositories; --pick 2 loads number 2 with licence and credit
npm run bring -- "lighting"                    # any other file or folder by name: skills, scripts, pictures, blueprints
npm run bring -- "lighting" --pick 1 [--from skills] [--to videos/<name>]    # copies it, default: brought/
```
In a story `"model": "find:airplane"` is enough. Music: leave `music` out or give one mood, `"music": "epic"`; the app chooses a gentle track and mixes it, no own `volume`, `level` or ffmpeg mix. `videos/` and `brought/` stay out of git. A fetch refused in a cloud chat: add that repository to the chat, then `npm run ready` again.

| name | repository | what it gives |
|---|---|---|
| flow | VENOXAL-Flow- | stories, maps, scenes, checks, export (the commands above) |
| library | Venoxal-3d-library | 3D models, people, sounds, music, HDRIs |
| vault | Venoxal-story-vault | video ideas (`npm run director -- vault`) |
| models | free-3d-models | 8,500 free models |
| sdf, build123d | sdf, build123d | round shapes, exact parts (`npm run model -- sdf boulder`, `-- cad ocean_bridge`) |
| skills, awesome | blender-skills, awesome-blender | know-how and links (`npm run model -- help "water light"`) |

Rules: videos in English, 9:16. Work on scenes, maps or the app belongs in VENOXAL-Flow-, models and sounds in Venoxal-3d-library. Never commit keys or files of other repositories. No paid services, no NC or ND licences.

## An own Blender scene (only when no ready-made scene fits)
```bash
python3 tools/claude/blender_run.py --check scene.py      # syntax, camera, lights, textures, no render
python3 tools/claude/blender_run.py --preview scene.py    # small fast picture + check for black, white or empty
python3 tools/claude/blender_run.py --scene-info x.blend  # one line about the scene
python3 tools/claude/blender_run.py scene.py              # full run, at most 12 lines, log: /tmp/blender_run.log
python3 tools/claude/blender_qa.py out.mp4                # black, blown-out, empty or frozen frames
```
Blender comes from pip (bpy). Compiling this source (`build_files/linux/setup_headless.sh`) is possible but not needed for videos; the tools use the compiled program when it is there. MCP servers: `.mcp.json`. 95 Blender skills: `.agents/skills/`.

Python API (5.x): EEVEE is `'BLENDER_EEVEE'` (not `_NEXT`); Cycles on CPU with `scene.cycles.use_denoising = True`; compositor is `scene.compositing_node_group`; Principled BSDF uses `'Specular IOR Level'`, `'Coat Weight'`, `'Subsurface Weight'`; imports are `bpy.ops.import_scene.gltf` and `bpy.ops.wm.stl_import`.

Tests of the connection: `npm run test:venoxal`.
