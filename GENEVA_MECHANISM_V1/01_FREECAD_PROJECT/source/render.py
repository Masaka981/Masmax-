"""Shaded orthographic renderer (OCC tessellation -> painter's algorithm with
subdivided triangles, PIL rasteriser).  Used for report/instruction images."""
import math
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopoDS import TopoDS
from OCP.TopLoc import TopLoc_Location

import assembly as A


@lru_cache(maxsize=None)
def local_mesh(key, lin=0.08, ang=0.25):
    shp = A.shape_of(key)
    BRepMesh_IncrementalMesh(shp, lin, False, ang, True).Perform()
    V, F = [], []
    off = 0
    ex = TopExp_Explorer(shp, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face(ex.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(f, loc)
        if tri is not None:
            tr = loc.Transformation()
            nodes = [tri.Node(i).Transformed(tr) for i in range(1, tri.NbNodes() + 1)]
            V += [(p.X(), p.Y(), p.Z()) for p in nodes]
            rev = f.Orientation() == TopAbs_REVERSED
            for i in range(1, tri.NbTriangles() + 1):
                t3 = tri.Triangle(i); a, b, c = t3.Value(1), t3.Value(2), t3.Value(3)
                F.append((off + a - 1, off + c - 1, off + b - 1) if rev else (off + a - 1, off + b - 1, off + c - 1))
            off += len(nodes)
        ex.Next()
    return np.array(V, float), np.array(F, int)


def trsf_matrix(t):
    m = np.eye(4)
    for i in range(3):
        for j in range(4):
            m[i, j] = t.Value(i + 1, j + 1)
    return m


def subdivide(tris, maxlen):
    out = []
    while len(tris):
        e = np.max(np.stack([np.linalg.norm(tris[:, 0] - tris[:, 1], axis=1),
                             np.linalg.norm(tris[:, 1] - tris[:, 2], axis=1),
                             np.linalg.norm(tris[:, 2] - tris[:, 0], axis=1)]), axis=0)
        ok = e <= maxlen
        out.append(tris[ok])
        big = tris[~ok]
        if not len(big):
            break
        a, b, c = big[:, 0], big[:, 1], big[:, 2]
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        tris = np.concatenate([np.stack([a, ab, ca], 1), np.stack([ab, b, bc], 1),
                               np.stack([ca, bc, c], 1), np.stack([ab, bc, ca], 1)])
    return np.concatenate(out) if out else tris


def view_basis(azim=-55.0, elev=28.0):
    az, el = math.radians(azim), math.radians(elev)
    d = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])  # towards viewer
    up = np.array([0, 0, 1.0])
    right = np.cross(up, d); right /= np.linalg.norm(right)
    upv = np.cross(d, right)
    return d, right, upv


def render(items, path, size=(1600, 1150), azim=-55.0, elev=28.0, maxlen=6.0, labels=None,
           highlight=None, ghost=None, title=None, bg=(255, 255, 255), margin=0.06, extent=None):
    """items: list of (key, trsf, rgb, tag).  highlight: set of tags drawn
    normally while others are lightened; ghost: set of tags drawn very light."""
    d, right, upv = view_basis(azim, elev)
    light = d * 0.55 + right * -0.35 + upv * 0.75; light /= np.linalg.norm(light)
    all_tris, all_col, anchors = [], [], {}
    for key, trsf, rgb, tag in items:
        V, F = local_mesh(key)
        if not len(F):
            continue
        M = trsf_matrix(trsf)
        Vw = V @ M[:3, :3].T + M[:3, 3]
        tris = Vw[F]
        n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        keep = (n @ d) > 1e-12
        tris = tris[keep]
        tris = subdivide(tris, maxlen)
        n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        nn = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        shade = 0.38 + 0.62 * np.clip(nn @ light, 0, 1) ** 0.9
        col = np.array(rgb, float)
        if highlight is not None and tag not in highlight:
            col = col * 0.35 + 0.65
        if ghost is not None and tag in ghost:
            col = col * 0.15 + 0.85
        all_tris.append(tris)
        all_col.append(np.clip(np.outer(shade, col) + 0.08 * (shade[:, None] > 0.95), 0, 1))
        if len(tris):
            cen = tris.mean(axis=1); dd = cen @ d
            sel = cen[dd >= np.quantile(dd, 0.7)]
            anchors.setdefault(tag, []).append(sel.mean(axis=0))
    T = np.concatenate(all_tris); Cc = np.concatenate(all_col)
    sx = T @ right; sy = T @ upv; dep = (T @ d).mean(axis=1)
    if extent is None:
        x0, x1, y0, y1 = sx.min(), sx.max(), sy.min(), sy.max()
    else:
        x0, x1, y0, y1 = extent
    W, H = size
    ss = 2
    s = min(W * (1 - 2 * margin) / (x1 - x0), H * (1 - 2 * margin) / (y1 - y0)) * ss
    ox = (W * ss - s * (x1 - x0)) / 2 - s * x0
    oy = (H * ss - s * (y1 - y0)) / 2 + s * y1
    px = sx * s + ox; py = -sy * s + oy
    order = np.argsort(dep)
    img = Image.new("RGB", (W * ss, H * ss), bg)
    dr = ImageDraw.Draw(img)
    cols = (Cc * 255).astype(np.uint8)
    for i in order:
        c = tuple(int(v) for v in cols[i])
        dr.polygon([(px[i, 0], py[i, 0]), (px[i, 1], py[i, 1]), (px[i, 2], py[i, 2])], fill=c, outline=c)
    img = img.resize((W, H), Image.LANCZOS)
    proj = lambda p: (float(p @ right * s + ox) / ss, float(-(p @ upv) * s + oy) / ss)
    if labels:
        _labels(img, labels, anchors, proj)
    if title:
        dr2 = ImageDraw.Draw(img)
        dr2.text((20, 14), title, fill=(20, 20, 20), font=_font(26))
    img.save(path)
    return proj, (x0, x1, y0, y1)


def _font(sz):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def _labels(img, labels, anchors, proj):
    """labels: dict tag -> text.  Draws balloons with leaders arranged around the image."""
    dr = ImageDraw.Draw(img)
    W, H = img.size
    f = _font(20)
    pts = []
    for tag, text in labels.items():
        if tag not in anchors:
            continue
        p = np.mean(anchors[tag], axis=0)
        pts.append((tag, text, proj(p)))
    cx = W / 2
    left = sorted([q for q in pts if q[2][0] < cx], key=lambda q: q[2][1])
    rightp = sorted([q for q in pts if q[2][0] >= cx], key=lambda q: q[2][1])
    for side, group in ((0, left), (1, rightp)):
        n = len(group)
        for k, (tag, text, (x, y)) in enumerate(group):
            ty = 70 + (H - 140) * (k + 0.5) / max(n, 1)
            tx = 60 if side == 0 else W - 60
            dr.line([(x, y), (tx + (28 if side == 0 else -28), ty)], fill=(30, 30, 30), width=2)
            dr.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(30, 30, 30))
            r = 27
            dr.ellipse([tx - r, ty - r, tx + r, ty + r], fill=(255, 255, 255), outline=(30, 30, 30), width=2)
            tw = dr.textlength(text, font=f)
            dr.text((tx - tw / 2, ty - 12), text, fill=(10, 10, 10), font=f)
