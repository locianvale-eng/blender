#!/usr/bin/env python3
"""Zero-dependency stdio MCP server exposing low-token Blender, QA & 3D library tools to Claude."""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
RUNNER = os.path.join(HERE, "blender_run.py")
QA = os.path.join(HERE, "blender_qa.py")
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ASSET_SCRIPT = os.path.abspath(os.path.join(
    os.environ.get("VENOXAL_3D_LIBRARY") or os.path.join(REPO_ROOT, "..", "Venoxal-3d-library"),
    "scripts", "asset.mjs",
))

TOOLS = [
    {
        "name": "blender_version",
        "description": "Return installed headless Blender and bpy module versions in one compact line.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "blender_check",
        "description": "Dry-run and validate a Blender Python script or .blend scene without rendering (catches missing camera/lights/textures cleanly).",
        "inputSchema": {
            "type": "object",
            "properties": {"target": {"type": "string", "description": "Path to .py script or .blend file"}},
            "required": ["target"],
        },
    },
    {
        "name": "blender_preview",
        "description": "Render a fast low-res preview PNG (default 320x180, 4 samples) and automatically run frame QA checks.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "target": {"type": "string", "description": "Path to .py script or .blend file"},
                "out": {"type": "string", "default": "/tmp/blender_preview.png"},
                "samples": {"type": "integer", "default": 4},
                "res": {"type": "string", "default": "320x180"},
            },
            "required": ["target"],
        },
    },
    {
        "name": "blender_qa",
        "description": "Check rendered PNGs, frame folders, or MP4/MOV clips for all-black unlit frames, overexposed white frames, empty frustums, or frozen animation.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "target": {"type": "string", "description": "Path to image, directory, or video"},
                "fps": {"type": "integer", "default": 12},
                "static": {"type": "boolean", "default": False},
            },
            "required": ["target"],
        },
    },
    {
        "name": "asset_search",
        "description": "Search 37,000+ free CC0/CC-BY 3D models, SFX, and documentary music in Venoxal-3d-library (zero API keys, <=15 lines).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "type": {"type": "string", "enum": ["all", "model3d", "sfx", "music", "hdri"], "default": "all"},
                "limit": {"type": "integer", "default": 10},
            },
            "required": ["query"],
        },
    },
    {
        "name": "generate_sdf_mesh",
        "description": "Generate an organic/boolean 3D STL mesh using fogleman/sdf without writing Blender mesh code (presets: chamfer_cube, hollow_frame, twisted_torus, gyroid_sphere, arch_gateway).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "preset": {"type": "string", "default": "twisted_torus"},
                "out": {"type": "string", "default": "/tmp/sdf_mesh.stl"},
                "samples": {"type": "integer", "default": 32768},
            },
            "required": ["out"],
        },
    },
    {
        "name": "generate_cad_mesh",
        "description": "Generate a precision parametric CAD 3D GLB/STL model using build123d (presets: pedestal, column, arch_bridge, dome_pavilion).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "preset": {"type": "string", "default": "arch_bridge"},
                "out": {"type": "string", "default": "/tmp/cad_mesh.glb"},
            },
            "required": ["out"],
        },
    },
    {
        "name": "awesome_search",
        "description": "Search the offline awesome-blender catalog of Blender add-ons, AI/MCP tools, textures, and 3D resources.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "limit": {"type": "integer", "default": 10},
            },
            "required": ["query"],
        },
    },
]


def run_tool(name: str, args: dict) -> tuple[str, bool]:
    bpy_py = os.environ.get("BLENDER_PYTHON") or os.path.expanduser("~/.venoxal/bpyenv/bin/python")
    gen_script = os.path.join(HERE, "blender_gen.py")
    if name == "blender_version":
        p = subprocess.run([bpy_py, "-c", "import bpy; print('bpy ' + bpy.app.version_string)"], capture_output=True, text=True)
        found = shutil.which("blender")
        b = subprocess.run([found, "--version"], capture_output=True, text=True).stdout if found else ""
        # the module from pip is enough for every tool here; the compiled program is optional
        out = "\n".join([b.splitlines()[0] if b else "blender program: not compiled (not needed)", p.stdout.strip() or "bpy: missing, run npm run ready"])
        return out, not (b or p.stdout.strip())
    if name == "blender_check":
        r = subprocess.run([sys.executable, RUNNER, "--check", args["target"]], capture_output=True, text=True)
        return (r.stdout or r.stderr).strip(), (r.returncode != 0)
    if name == "blender_preview":
        cmd = [
            sys.executable, RUNNER,
            "--preview", args["target"],
            "--out", args.get("out", "/tmp/blender_preview.png"),
            "--samples", str(args.get("samples", 4)),
            "--res", args.get("res", "320x180"),
        ]
        r = subprocess.run(cmd, capture_output=True, text=True)
        return (r.stdout or r.stderr).strip(), (r.returncode != 0)
    if name == "blender_qa":
        cmd = [sys.executable, QA, args["target"], "--fps", str(args.get("fps", 12))]
        if args.get("static"):
            cmd.append("--static")
        r = subprocess.run(cmd, capture_output=True, text=True)
        return (r.stdout or r.stderr).strip(), (r.returncode != 0)
    if name == "asset_search":
        if not os.path.exists(ASSET_SCRIPT):
            return f"Venoxal-3d-library not found at {ASSET_SCRIPT}", True
        cmd = ["node", ASSET_SCRIPT, "search", args["query"], "--type", args.get("type", "all"), "--limit", str(args.get("limit", 10))]
        r = subprocess.run(cmd, capture_output=True, text=True)
        return (r.stdout or r.stderr).strip(), (r.returncode != 0)
    if name == "generate_sdf_mesh":
        cmd = [bpy_py, gen_script, "sdf", "--preset", args.get("preset", "twisted_torus"), "--out", args["out"], "--samples", str(args.get("samples", 32768))]
        r = subprocess.run(cmd, capture_output=True, text=True)
        return (r.stdout or r.stderr).strip(), (r.returncode != 0)
    if name == "generate_cad_mesh":
        cmd = [bpy_py, gen_script, "cad", "--preset", args.get("preset", "arch_bridge"), "--out", args["out"]]
        r = subprocess.run(cmd, capture_output=True, text=True)
        return (r.stdout or r.stderr).strip(), (r.returncode != 0)
    if name == "awesome_search":
        cmd = [bpy_py, gen_script, "awesome", args["query"], "--limit", str(args.get("limit", 10))]
        r = subprocess.run(cmd, capture_output=True, text=True)
        return (r.stdout or r.stderr).strip(), (r.returncode != 0)
    return f"Unknown tool: {name}", True


def reply(req_id, result=None, error=None):
    msg = {"jsonrpc": "2.0", "id": req_id}
    if error is not None:
        msg["error"] = error
    else:
        msg["result"] = result
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def main():
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            req = json.loads(raw)
        except Exception:
            continue
        method = req.get("method")
        req_id = req.get("id")
        if method == "notifications/initialized" or req_id is None:
            continue
        if method == "initialize":
            proto = (req.get("params") or {}).get("protocolVersion", "2024-11-05")
            reply(req_id, {
                "protocolVersion": proto,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "venoxal-blender", "version": "1.0.0"},
            })
        elif method == "ping":
            reply(req_id, {})
        elif method == "tools/list":
            reply(req_id, {"tools": TOOLS})
        elif method == "tools/call":
            params = req.get("params") or {}
            text_out, is_err = run_tool(params.get("name", ""), params.get("arguments") or {})
            reply(req_id, {"content": [{"type": "text", "text": text_out}], "isError": is_err})
        else:
            reply(req_id, error={"code": -32601, "message": f"Method not found: {method}"})


if __name__ == "__main__":
    main()
