#!/usr/bin/env python3
"""Compact 3D/render mistake catcher for headless Blender (<=15 lines output)."""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys


def check_media(target: str, fps: int = 12, expect_motion: bool = True) -> dict:
    target = os.path.abspath(target)
    if not os.path.exists(target):
        return {"ok": False, "problems": [{"kind": "missing", "level": "bad", "text": f"Missing path: {target}"}]}

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"ok": False, "problems": [{"kind": "no-ffmpeg", "level": "bad", "text": "ffmpeg not found on PATH"}]}

    w, h = 96, 54
    cmd = [ffmpeg, "-v", "error"]
    inp = target
    if os.path.isdir(target):
        imgs = sorted(glob.glob(os.path.join(target, "*.png")) + glob.glob(os.path.join(target, "*.jpg")))
        if not imgs:
            return {"ok": False, "problems": [{"kind": "no-frames", "level": "bad", "text": f"No frames in {target}"}]}
        if len(imgs) == 1:
            inp = imgs[0]
            expect_motion = False
        else:
            # Build concat list via glob pattern if numbered, else inspect image2 glob
            cmd += ["-framerate", str(fps), "-pattern_type", "glob", "-i", os.path.join(target, "*.png")]
            inp = None
    elif target.lower().endswith((".png", ".jpg", ".jpeg")):
        expect_motion = False

    if inp is not None:
        cmd += ["-i", inp]
    vf = [f"scale={w}:{h}:flags=area"]
    if expect_motion:
        vf.insert(0, f"fps={fps}")
    cmd += ["-an", "-sn", "-vf", ",".join(vf), "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]

    raw = subprocess.check_output(cmd)
    frame_bytes = w * h * 3
    n_frames = len(raw) // frame_bytes
    if n_frames == 0:
        return {"ok": False, "problems": [{"kind": "no-frames", "level": "bad", "text": "Decoded 0 frames"}]}

    dark, bright, flat, frozen = [], [], [], []
    prev_luma = None
    n_px = w * h
    for idx in range(n_frames):
        chunk = raw[idx * frame_bytes : (idx + 1) * frame_bytes]
        lumas = [
            (chunk[j] * 0.299 + chunk[j + 1] * 0.587 + chunk[j + 2] * 0.114) / 255.0
            for j in range(0, frame_bytes, 3)
        ]
        mean = sum(lumas) / n_px
        var = sum((x - mean) ** 2 for x in lumas) / n_px
        std = var ** 0.5
        if mean < 0.025 and std < 0.04:
            dark.append(idx + 1)
        elif mean > 0.96 and std < 0.05:
            bright.append(idx + 1)
        elif std < 0.025:
            flat.append(idx + 1)
        if expect_motion and prev_luma is not None:
            diff = sum(abs(a - b) for a, b in zip(lumas, prev_luma)) / n_px
            if diff < 0.002:
                frozen.append(idx + 1)
        prev_luma = lumas

    problems = []
    if dark:
        problems.append({"kind": "black-frames", "level": "bad", "text": f"All-black/unlit frame(s) {dark[:6]}: check lights/camera"})
    if bright:
        problems.append({"kind": "overexposed", "level": "bad", "text": f"Blown-out white frame(s) {bright[:6]}: lower exposure/light"})
    if len(flat) >= (1 if not expect_motion else max(2, fps // 2)):
        problems.append({"kind": "empty-frames", "level": "bad", "text": f"Empty uniform frame(s) {flat[:6]}: subject outside camera frustum"})
    if expect_motion and n_frames >= max(3, fps) and len(frozen) >= fps:
        problems.append({"kind": "frozen-motion", "level": "note", "text": f"Frozen motion ({len(frozen)} static frames): check animation keyframes"})

    return {"ok": not any(p["level"] == "bad" for p in problems), "frames": n_frames, "problems": problems}


def main() -> int:
    ap = argparse.ArgumentParser(description="Low-token QA for Blender renders & videos")
    ap.add_argument("target", help="PNG image, directory of frames, or MP4/MOV video")
    ap.add_argument("--fps", type=int, default=12)
    ap.add_argument("--static", action="store_true", help="Do not warn on static frames")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    res = check_media(args.target, fps=args.fps, expect_motion=not args.static)
    if args.json:
        print(json.dumps(res, indent=2))
    elif not res["problems"]:
        print(f"QA OK ({res.get('frames', 0)} frame(s), 0 issues)")
    else:
        for p in res["problems"][:12]:
            tag = "FAIL" if p["level"] == "bad" else "WARN"
            print(f"{tag} [{p['kind']}] {p['text']}")
        print(f"QA {'PASS' if res['ok'] else 'FAIL'} ({res.get('frames', 0)} frame(s))")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
