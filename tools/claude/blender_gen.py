#!/home/antigravity/.venoxal/bpyenv/bin/python
"""Procedural SDF (fogleman/sdf), parametric CAD (build123d), and awesome-blender catalog helper."""
import argparse
import glob
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
AWESOME_DIR = os.path.join(HERE, "awesome_blender")


def cmd_sdf(preset: str, out: str, samples: int) -> int:
    import sdf

    presets = {
        "chamfer_cube": lambda: sdf.sphere(1.0) & sdf.box(1.45),
        "hollow_frame": lambda: (sdf.box(1.6) - sdf.cylinder(0.55) - sdf.cylinder(0.55).orient(sdf.X) - sdf.cylinder(0.55).orient(sdf.Y)),
        "twisted_torus": lambda: sdf.torus(1.0, 0.32).twist(2.4),
        "gyroid_sphere": lambda: sdf.sphere(1.1) & sdf.gyroid(wavelength=0.45, thickness=0.08),
        "arch_gateway": lambda: (sdf.box((2.2, 0.8, 2.2)) - sdf.cylinder(0.65).orient(sdf.Y).translate((0, 0, -0.3))),
    }
    if preset not in presets:
        print(f"FAIL unknown sdf preset: {preset} (choices: {', '.join(presets)})")
        return 2
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    f = presets[preset]()
    f.save(out, samples=samples, verbose=False)
    print(f"SDF OK | preset={preset} out={out} bytes={os.path.getsize(out)}")
    return 0


def cmd_cad(preset: str, out: str) -> int:
    import build123d as b3d

    with b3d.BuildPart() as part:
        if preset == "pedestal":
            b3d.Box(2.4, 2.4, 0.35)
            with b3d.Locations((0, 0, 0.7)):
                b3d.Box(1.5, 1.5, 1.1)
            with b3d.Locations((0, 0, 1.35)):
                b3d.Box(1.9, 1.9, 0.2)
            b3d.fillet(part.edges(), radius=0.04)
        elif preset == "column":
            b3d.Cylinder(0.75, 0.3)
            with b3d.Locations((0, 0, 1.6)):
                b3d.Cylinder(0.5, 3.0)
            with b3d.Locations((0, 0, 3.15)):
                b3d.Box(1.35, 1.35, 0.25)
            b3d.fillet(part.edges(), radius=0.03)
        elif preset == "arch_bridge":
            b3d.Box(5.0, 1.6, 1.8)
            with b3d.Locations((-1.2, 0, -0.25), (1.2, 0, -0.25)):
                b3d.Cylinder(0.75, 2.0, rotation=(90, 0, 0), mode=b3d.Mode.SUBTRACT)
            b3d.fillet(part.edges().filter_by(b3d.Axis.Z), radius=0.05)
        elif preset == "dome_pavilion":
            b3d.Cylinder(2.0, 0.25)
            with b3d.Locations((0, 0, 1.2)):
                b3d.Sphere(1.4)
            with b3d.Locations((0, 0, 0.4)):
                b3d.Cylinder(2.2, 1.6, mode=b3d.Mode.SUBTRACT)
        elif preset == "ocean_bridge":
            # Twin-pylon ocean suspension bridge segment (16m long deck, tall towers, deep piers, catenary cables)
            import math as _m
            with b3d.Locations((0, 0, 2.2)):
                b3d.Box(16.0, 1.4, 0.35)
            for px in (-4.2, 4.2):
                for py in (-0.55, 0.55):
                    with b3d.Locations((px, py, 2.2)):
                        b3d.Box(0.35, 0.28, 7.6)
                with b3d.Locations((px, 0, 5.6)):
                    b3d.Box(0.32, 1.35, 0.3)
                with b3d.Locations((px, 0, -1.2)):
                    b3d.Box(0.75, 1.7, 2.2)
            def _cable_z(x_val):
                if abs(x_val) <= 4.2:
                    return 3.0 + 2.75 * ((abs(x_val) / 4.2) ** 2)
                return 5.75 - 3.35 * ((abs(x_val) - 4.2) / 3.8)
            for py in (-0.55, 0.55):
                for sx in range(-7, 8, 2):
                    cz = _cable_z(sx)
                    rod_h = max(0.2, cz - 2.35)
                    with b3d.Locations((sx, py, 2.35 + rod_h * 0.5)):
                        b3d.Cylinder(0.035, rod_h)
                pts = [(-8.0 + i * 0.8) for i in range(21)]
                for x0, x1 in zip(pts[:-1], pts[1:]):
                    z0, z1 = _cable_z(x0), _cable_z(x1)
                    dx, dz = x1 - x0, z1 - z0
                    seg_len = _m.hypot(dx, dz) + 0.04
                    ang = -_m.degrees(_m.atan2(dz, dx))
                    with b3d.Locations(((x0 + x1) * 0.5, py, (z0 + z1) * 0.5)):
                        b3d.Box(seg_len, 0.09, 0.09, rotation=(0, ang, 0))
        else:
            print("FAIL unknown cad preset (choices: pedestal, column, arch_bridge, dome_pavilion, ocean_bridge)")
            return 2

    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    if out.lower().endswith((".glb", ".gltf")):
        b3d.export_gltf(part.part.scale(1000.0) if hasattr(part.part, "scale") else part.part, out, binary=out.lower().endswith(".glb"))
    else:
        b3d.export_stl(part.part, out)
    print(f"CAD OK | preset={preset} out={out} bytes={os.path.getsize(out)}")
    return 0


def cmd_awesome(query: str, limit: int) -> int:
    q = query.lower().strip()
    hits = []
    for path in sorted(glob.glob(os.path.join(AWESOME_DIR, "*", "*.yaml"))):
        if os.path.basename(path).startswith("_"):
            continue
        cat = os.path.basename(os.path.dirname(path))
        cur = {}
        with open(path, encoding="utf-8") as f:
            for raw in f:
                line = raw.rstrip("\n")
                s = line.strip()
                if s.startswith("- id:"):
                    if cur.get("title"):
                        hits.append(cur)
                    cur = {"cat": cat, "id": s.split(":", 1)[1].strip()}
                elif cur and ":" in s and not s.startswith("-"):
                    k, v = s.split(":", 1)
                    if k in ("title", "url", "description", "paid"):
                        cur[k] = v.strip().strip("'\"")
            if cur.get("title"):
                hits.append(cur)
    matched = [
        h for h in hits
        if q in f"{h.get('title', '')} {h.get('description', '')} {h.get('id', '')} {h.get('cat', '')}".lower()
    ]
    if not matched:
        print(f"No awesome-blender entries matched '{query}' ({len(hits)} indexed).")
        return 0
    print(f"Found {len(matched)} match(es) in awesome-blender ({len(hits)} total):")
    for h in matched[:limit]:
        tag = " [paid]" if h.get("paid") == "true" else ""
        print(f"- [{h['cat']}] {h['title']}{tag}: {h.get('description', '')[:95]} ({h.get('url', '')})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Procedural SDF/CAD mesh generator & awesome-blender search")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_sdf = sub.add_parser("sdf", help="Generate organic/boolean STL via fogleman/sdf")
    p_sdf.add_argument("--preset", default="chamfer_cube")
    p_sdf.add_argument("--out", required=True)
    p_sdf.add_argument("--samples", type=int, default=2**15)

    p_cad = sub.add_parser("cad", help="Generate parametric CAD GLB/STL via build123d")
    p_cad.add_argument("--preset", default="arch_bridge")
    p_cad.add_argument("--out", required=True)

    p_aw = sub.add_parser("awesome", help="Search offline awesome-blender add-ons & resources")
    p_aw.add_argument("query")
    p_aw.add_argument("--limit", type=int, default=10)

    args = ap.parse_args()
    if args.cmd == "sdf":
        return cmd_sdf(args.preset, args.out, args.samples)
    if args.cmd == "cad":
        return cmd_cad(args.preset, args.out)
    return cmd_awesome(args.query, args.limit)


if __name__ == "__main__":
    sys.exit(main())
