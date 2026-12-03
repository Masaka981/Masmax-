"""PHASE 7/10 - STL watertightness and mesh-quality checks (needs trimesh, manifold3d, numpy).

For every STL in STL/Individual_Components and STL/Print_Ready:
  * watertight (every edge shared by exactly two faces), consistent winding,
    positive volume (outward normals), single body where expected
  * degenerate / duplicate faces, Euler characteristic -> genus
  * accepted by the manifold3d kernel (strict 2-manifold check)
  * mesh volume vs exact CAD (B-rep) volume from SOURCE/build/parts_meta.json
  * print-ready files: lie on z = 0, fit a 220 x 220 x 250 mm build volume
Writes SOURCE/build/validation_stl.json; exit code 1 on failure.
"""
import glob
import json
import os
import sys

import numpy as np
import trimesh
import manifold3d

import gb_params
import components

PRJ = gb_params.PROJECT
BUILD = os.path.join(PRJ, "SOURCE", "build")
BED = (220.0, 220.0, 250.0)


def check(fn, cad_volume=None, print_ready=False):
    m = trimesh.load(fn, force="mesh", process=False)
    m_proc = trimesh.load(fn, force="mesh")          # merges duplicate vertices (STL has none shared)
    r = dict(file=os.path.relpath(fn, PRJ), faces=int(len(m_proc.faces)), vertices=int(len(m_proc.vertices)))
    r["watertight"] = bool(m_proc.is_watertight)
    r["winding_consistent"] = bool(m_proc.is_winding_consistent)
    r["volume_mm3"] = float(m_proc.volume)
    r["is_volume"] = bool(m_proc.is_volume)
    bodies = m_proc.split(only_watertight=False)
    r["bodies"] = len(bodies)
    areas = m_proc.area_faces
    r["degenerate_faces"] = int((areas < 1e-10).sum())
    r["duplicate_faces"] = int(len(m_proc.faces) - len(np.unique(np.sort(m_proc.faces, axis=1), axis=0)))
    r["euler"] = int(m_proc.euler_number)
    r["genus"] = int((2 - m_proc.euler_number) // 2) if r["bodies"] == 1 else None
    # strict manifold check
    try:
        mesh = manifold3d.Mesh(vert_properties=np.asarray(m_proc.vertices, dtype=np.float32),
                               tri_verts=np.asarray(m_proc.faces, dtype=np.uint32))
        mf = manifold3d.Manifold(mesh)
        st = mf.status()
        r["manifold3d_status"] = str(st).split(".")[-1]
        r["manifold3d_ok"] = (r["manifold3d_status"] == "NoError")
    except Exception as e:  # pragma: no cover
        r["manifold3d_status"] = repr(e)
        r["manifold3d_ok"] = False
    # edge length stats (mesh resolution)
    el = m_proc.edges_unique_length
    r["edge_len_min"], r["edge_len_max"] = float(el.min()), float(el.max())
    if cad_volume:
        r["cad_volume_mm3"] = cad_volume
        r["volume_dev_pct"] = 100.0 * (r["volume_mm3"] - cad_volume) / cad_volume
    bb = m_proc.bounds
    r["bbox"] = [float(x) for x in (bb[1] - bb[0])]
    if print_ready:
        r["z_min"] = float(bb[0][2])
        r["fits_bed_220x220x250"] = bool(all(r["bbox"][i] <= BED[i] for i in range(3)))
        # bed contact area: faces lying on z=0 facing down
        tri = m_proc.triangles
        on_bed = (np.abs(tri[:, :, 2]).max(axis=1) < 1e-4) & (m_proc.face_normals[:, 2] < -0.99)
        r["bed_contact_mm2"] = float(areas[on_bed].sum())
    ok = (r["watertight"] and r["winding_consistent"] and r["is_volume"] and r["volume_mm3"] > 0
          and r["degenerate_faces"] == 0 and r["duplicate_faces"] == 0 and r["manifold3d_ok"]
          and r["bodies"] == 1)
    if cad_volume:
        ok = ok and abs(r["volume_dev_pct"]) < 0.5
    if print_ready:
        ok = ok and abs(r["z_min"]) < 1e-3 and r["fits_bed_220x220x250"] and r["bed_contact_mm2"] > 10.0
    r["ok"] = bool(ok)
    return r


def main():
    meta = json.load(open(os.path.join(BUILD, "parts_meta.json")))
    vol_by_base = {f"{v['id']}_{v['name']}": v["volume_mm3"] for v in meta.values()}
    res = []
    for fn in sorted(glob.glob(os.path.join(PRJ, "STL", "Individual_Components", "*.stl"))):
        b = os.path.basename(fn)[:-4]
        res.append(check(fn, vol_by_base.get(b)))
    for fn in sorted(glob.glob(os.path.join(PRJ, "STL", "Print_Ready", "*.stl"))):
        b = os.path.basename(fn)[:-4].rsplit("_x", 1)[0]
        res.append(check(fn, vol_by_base.get(b), print_ready=True))
    expected = len(components.all_printed()) * 2
    out = dict(files=res, n_files=len(res), expected=expected, ok=all(r["ok"] for r in res) and len(res) == expected)
    json.dump(out, open(os.path.join(BUILD, "validation_stl.json"), "w"), indent=1)
    for r in res:
        print(f"{'PASS' if r['ok'] else 'FAIL'} {r['file']:62s} faces={r['faces']:7d} wt={r['watertight']} "
              f"manifold={r['manifold3d_ok']} genus={r['genus']} dV={r.get('volume_dev_pct', 0):+.3f}%"
              + (f" bed={r['bed_contact_mm2']:.0f}mm2" if 'bed_contact_mm2' in r else ""))
    print("STL VALIDATION:", "PASS" if out["ok"] else "FAIL", f"({len(res)}/{expected} files)")
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
