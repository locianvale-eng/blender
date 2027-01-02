#!/usr/bin/env python3
"""Low-token CLI wrapper for headless Blender (keeps output <=15 lines, full logs in /tmp/blender_run.log)."""
import argparse
import json
import os
import py_compile
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ASSET_SCRIPT = os.path.abspath(os.path.join(
    os.environ.get("VENOXAL_3D_LIBRARY") or os.path.join(REPO_ROOT, "..", "Venoxal-3d-library"),
    "scripts", "asset.mjs",
))
QA_SCRIPT = os.path.join(HERE, "blender_qa.py")
LOG_FILE = "/tmp/blender_run.log"


BPY_PYTHON = os.environ.get("BLENDER_PYTHON") or os.path.expanduser("~/.venoxal/bpyenv/bin/python")
# Blender from pip has no `blender` program: this reads the same few arguments and does the same with the module.
BPY_SHIM = """
import sys, runpy, bpy
a = sys.argv[1:]; own = a[a.index('--') + 1:] if '--' in a else []; a = a[:a.index('--')] if '--' in a else a
if '--factory-startup' in a: bpy.ops.wm.read_factory_settings()
i = 0
while i < len(a):
    if a[i].endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=a[i])
    elif a[i] in ('--python', '--python-expr'):
        sys.argv = ['blender', '--', *own]
        if a[i] == '--python': runpy.run_path(a[i + 1], run_name='__main__')
        else: exec(compile(a[i + 1], 'expr', 'exec'), {'__name__': '__main__'})
        i += 1
    i += 1
"""


def blender_command() -> list[str]:
    """The compiled Blender if there is one, else the Blender module from pip (installed by `npm run ready`)."""
    try:
        return [find_blender()]
    except FileNotFoundError:
        if os.path.isfile(BPY_PYTHON):
            return [BPY_PYTHON, "-c", BPY_SHIM]
        raise


def find_blender() -> str:
    for c in [
        os.environ.get("BLENDER_BIN"),
        shutil.which("blender"),
        os.path.abspath(os.path.join(REPO_ROOT, "..", "build_linux_headless", "bin", "blender")),
    ]:
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    raise FileNotFoundError("Blender not found. Run: npm run ready")


def run_blender_cmd(args: list[str], timeout: int = 180) -> tuple[int, str]:
    proc = subprocess.run([*blender_command(), *args], capture_output=True, text=True, timeout=timeout)
    full_log = (proc.stdout or "") + "\n" + (proc.stderr or "")
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write(full_log)
    return proc.returncode, full_log


def cmd_check(target: str) -> int:
    if not os.path.exists(target):
        print(f"FAIL: file not found: {target}")
        return 1
    if target.endswith(".py"):
        try:
            py_compile.compile(target, doraise=True)
        except py_compile.PyCompileError as exc:
            print(f"FAIL syntax: {exc.msg}")
            return 1
    expr = (
        "import bpy, json; "
        f"exec(open({target!r}).read(), {{'__name__': '__main__'}}) if {target.endswith('.py')!r} else None; "
        "sc = bpy.context.scene; "
        "cams = [o.name for o in sc.objects if o.type == 'CAMERA']; "
        "lights = [o.name for o in sc.objects if o.type == 'LIGHT']; "
        "missing = [img.filepath for img in bpy.data.images if img.source == 'FILE' and not img.packed_file and not bpy.path.abspath(img.filepath)]; "
        "print('VENOXAL_CHECK:' + json.dumps({'engine': sc.render.engine, 'frames': [sc.frame_start, sc.frame_end], 'cameras': cams, 'lights': lights, 'objects': len(sc.objects), 'missing_textures': missing}))"
    )
    bl_args = ["-b", "--factory-startup"]
    if target.endswith(".blend"):
        bl_args.append(target)
    bl_args += ["--python-expr", expr]
    code, log = run_blender_cmd(bl_args)
    if code != 0:
        tail = [l for l in log.splitlines() if l.strip()][-10:]
        print("FAIL check:\n" + "\n".join(tail))
        return code
    for line in log.splitlines():
        if line.startswith("VENOXAL_CHECK:"):
            info = json.loads(line.split(":", 1)[1])
            warns = []
            if not info["cameras"]:
                warns.append("NO_CAMERA")
            if not info["lights"]:
                warns.append("NO_LIGHTS")
            if info["missing_textures"]:
                warns.append(f"MISSING_TEX({len(info['missing_textures'])})")
            print(f"CHECK OK | engine={info['engine']} objs={info['objects']} cams={len(info['cameras'])} lights={len(info['lights'])} frames={info['frames'][0]}..{info['frames'][1]}")
            if warns:
                print("WARN: " + ", ".join(warns))
            return 0
    print(f"CHECK DONE (no summary marker; full log: {LOG_FILE})")
    return 0


def cmd_preview(script_or_blend: str, out_png: str, samples: int, res: str) -> int:
    w, h = [int(x) for x in res.lower().split("x", 1)]
    out_png = os.path.abspath(out_png)
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    run_part = f"exec(open({os.path.abspath(script_or_blend)!r}).read(), {{'__name__': '__main__'}}) ; " if script_or_blend.endswith(".py") else ""
    expr = (
        "import bpy; "
        + run_part
        + "s = bpy.context.scene; "
        + "s.render.resolution_x = " + str(w) + "; "
        + "s.render.resolution_y = " + str(h) + "; "
        + "s.render.resolution_percentage = 100; "
        + "s.render.image_settings.file_format = 'PNG'; "
        + f"s.render.filepath = {out_png!r}; "
        + f"s.cycles.samples = {samples}; "
        + "bpy.ops.render.render(write_still=True)"
    )
    bl_args = ["-b", "--factory-startup"]
    if script_or_blend.endswith(".blend"):
        bl_args.append(script_or_blend)
    bl_args += ["--python-expr", expr]
    code, log = run_blender_cmd(bl_args)
    if code != 0 or not os.path.exists(out_png):
        tail = [l for l in log.splitlines() if l.strip()][-10:]
        print("FAIL preview:\n" + "\n".join(tail))
        return code or 1
    qa = subprocess.run([sys.executable, QA_SCRIPT, out_png, "--static"], capture_output=True, text=True)
    print(f"PREVIEW SAVED: {out_png} ({w}x{h}, {samples} spp)")
    if qa.stdout.strip():
        print(qa.stdout.strip())
    return qa.returncode


def cmd_scene_info(blend_file: str) -> int:
    expr = (
        "import bpy, json; s = bpy.context.scene; "
        "print('SCENE_INFO:' + json.dumps({'engine': s.render.engine, 'res': [s.render.resolution_x, s.render.resolution_y], 'fps': s.render.fps, 'frames': [s.frame_start, s.frame_end], 'camera': s.camera.name if s.camera else None, 'lights': [o.name for o in s.objects if o.type=='LIGHT'], 'meshes': [o.name for o in s.objects if o.type=='MESH'][:12]}))"
    )
    code, log = run_blender_cmd(["-b", blend_file, "--python-expr", expr])
    if code != 0:
        print("\n".join([l for l in log.splitlines() if l.strip()][-8:]))
        return code
    for l in log.splitlines():
        if l.startswith("SCENE_INFO:"):
            print(l.split(":", 1)[1])
            return 0
    return 1


def cmd_assets(query: str, kind: str, limit: int) -> int:
    if not os.path.exists(ASSET_SCRIPT):
        print(f"Asset library not found at {ASSET_SCRIPT}")
        return 1
    r = subprocess.run(["node", ASSET_SCRIPT, "search", query, "--type", kind, "--limit", str(limit)], capture_output=True, text=True)
    lines = [l for l in (r.stdout or r.stderr).splitlines() if l.strip()][:15]
    print("\n".join(lines) if lines else "no matches")
    return r.returncode


def main() -> int:
    ap = argparse.ArgumentParser(description="Compact low-token Blender CLI for Claude AI")
    ap.add_argument("--check", metavar="FILE", help="Compile-check & inspect .py or .blend without rendering")
    ap.add_argument("--preview", metavar="FILE", help="Render fast 320x180 4-spp PNG preview and run QA")
    ap.add_argument("--scene-info", metavar="BLEND", help="Compact JSON summary of .blend scene")
    ap.add_argument("--assets", metavar="QUERY", help="Search 37k+ Venoxal-3d-library assets")
    ap.add_argument("--type", default="all", help="Asset type: model3d|sfx|music|hdri|all")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--out", default="/tmp/blender_preview.png")
    ap.add_argument("--samples", type=int, default=4)
    ap.add_argument("--res", default="320x180")
    ap.add_argument("script", nargs="?", help="Python script to run headlessly")
    args, rest = ap.parse_known_args()

    if args.check:
        return cmd_check(args.check)
    if args.preview:
        return cmd_preview(args.preview, args.out, args.samples, args.res)
    if args.scene_info:
        return cmd_scene_info(args.scene_info)
    if args.assets:
        return cmd_assets(args.assets, args.type, args.limit)
    if args.script:
        bl_args = ["-b", "--factory-startup", "--python", args.script]
        if rest:
            bl_args += ["--", *rest]
        code, log = run_blender_cmd(bl_args, timeout=600)
        tail = [l for l in log.splitlines() if l.strip()][-12:]
        print("\n".join(tail))
        print(f"EXIT={code} (full log: {LOG_FILE})")
        return code
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
