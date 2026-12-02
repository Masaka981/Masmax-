"""Thin OpenCascade (OCP) modelling helpers - exact B-rep solids."""
import math
from OCP.gp import gp_Pnt, gp_Dir, gp_Ax1, gp_Ax2, gp_Vec, gp_Trsf, gp_Pln
from OCP.BRepPrimAPI import (BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeBox,
                             BRepPrimAPI_MakePrism, BRepPrimAPI_MakeRevol,
                             BRepPrimAPI_MakeSphere, BRepPrimAPI_MakeCone)
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace,
                                BRepBuilderAPI_Transform)
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse, BRepAlgoAPI_Common
from OCP.collections import List_TopoDS_Shape as TopTools_ListOfShape
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID, TopAbs_FACE, TopAbs_EDGE
from OCP.TopoDS import TopoDS


def cyl(r, h, x=0.0, y=0.0, z=0.0, axis=(0, 0, 1)):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, y, z), gp_Dir(*axis)), r, h).Shape()


def cone(r1, r2, h, x=0.0, y=0.0, z=0.0, axis=(0, 0, 1)):
    return BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(x, y, z), gp_Dir(*axis)), r1, r2, h).Shape()


def box(x0, y0, z0, dx, dy, dz):
    return BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), dx, dy, dz).Shape()


def cbox(cx, cy, z0, dx, dy, dz):
    """Box centred on (cx, cy) in plan."""
    return box(cx - dx / 2.0, cy - dy / 2.0, z0, dx, dy, dz)


def sphere(r, x=0.0, y=0.0, z=0.0):
    return BRepPrimAPI_MakeSphere(gp_Pnt(x, y, z), r).Shape()


def poly_face(pts, z=0.0):
    mp = BRepBuilderAPI_MakePolygon()
    for x, y in pts:
        mp.Add(gp_Pnt(x, y, z))
    mp.Close()
    return BRepBuilderAPI_MakeFace(mp.Wire(), True).Face()


def poly_prism(pts, z0, h):
    return BRepPrimAPI_MakePrism(poly_face(pts, z0), gp_Vec(0, 0, h)).Shape()


def revolve_profile(rz_pts):
    """Solid of revolution about Z from a closed (r, z) profile."""
    mp = BRepBuilderAPI_MakePolygon()
    for r, z in rz_pts:
        mp.Add(gp_Pnt(r, 0, z))
    mp.Close()
    f = BRepBuilderAPI_MakeFace(mp.Wire(), True).Face()
    return BRepPrimAPI_MakeRevol(f, gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), 2 * math.pi).Shape()


def hex_prism(af, h, x=0.0, y=0.0, z=0.0, rot_deg=0.0):
    rc = af / math.sqrt(3.0)
    pts = [(x + rc * math.cos(math.radians(rot_deg + 60 * k)),
            y + rc * math.sin(math.radians(rot_deg + 60 * k))) for k in range(6)]
    return poly_prism(pts, z, h)


def rounded_rect(cx, cy, z0, lx, ly, h, r):
    parts = [cbox(cx, cy, z0, lx - 2 * r, ly, h), cbox(cx, cy, z0, lx, ly - 2 * r, h)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(cyl(r, h, cx + sx * (lx / 2 - r), cy + sy * (ly / 2 - r), z0))
    return fuse(*parts)


def _clean(s):
    u = ShapeUpgrade_UnifySameDomain(s, True, True, True)
    u.Build()
    return u.Shape()


def fuse(*shapes):
    shapes = [s for s in shapes if s is not None]
    if len(shapes) == 1:
        return shapes[0]
    a = TopTools_ListOfShape(); a.Append(shapes[0])
    t = TopTools_ListOfShape()
    for s in shapes[1:]:
        t.Append(s)
    op = BRepAlgoAPI_Fuse(); op.SetArguments(a); op.SetTools(t); op.Build()
    assert op.IsDone()
    return _clean(op.Shape())


def cut(base, *tools):
    tools = [s for s in tools if s is not None]
    if not tools:
        return base
    a = TopTools_ListOfShape(); a.Append(base)
    t = TopTools_ListOfShape()
    for s in tools:
        t.Append(s)
    op = BRepAlgoAPI_Cut(); op.SetArguments(a); op.SetTools(t); op.Build()
    assert op.IsDone()
    return _clean(op.Shape())


def common(a, b):
    op = BRepAlgoAPI_Common(a, b)
    return op.Shape()


def trsf_shape(shape, trsf, copy=True):
    return BRepBuilderAPI_Transform(shape, trsf, copy).Shape()


def make_trsf(dx=0.0, dy=0.0, dz=0.0, rz_deg=0.0, rx_deg=0.0, ry_deg=0.0, about=(0.0, 0.0)):
    """Rotation(s) about axes through 'about' (plan point, for rz) then translation."""
    t = gp_Trsf()
    if rx_deg:
        r = gp_Trsf(); r.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0)), math.radians(rx_deg)); t = r.Multiplied(t)
    if ry_deg:
        r = gp_Trsf(); r.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 1, 0)), math.radians(ry_deg)); t = r.Multiplied(t)
    if rz_deg:
        r = gp_Trsf(); r.SetRotation(gp_Ax1(gp_Pnt(about[0], about[1], 0), gp_Dir(0, 0, 1)), math.radians(rz_deg)); t = r.Multiplied(t)
    tr = gp_Trsf(); tr.SetTranslation(gp_Vec(dx, dy, dz))
    return tr.Multiplied(t)


def move(shape, dx=0.0, dy=0.0, dz=0.0, rz=0.0, about=(0.0, 0.0), rx=0.0, ry=0.0):
    return trsf_shape(shape, make_trsf(dx, dy, dz, rz, rx, ry, about))


def rot_z(shape, deg, about=(0.0, 0.0)):
    return trsf_shape(shape, make_trsf(rz_deg=deg, about=about))


def d_bore_tool(d, flat_depth, z0, h, flat_dir_deg=0.0, x=0.0, y=0.0):
    """Void for a D-shaped bore: circle of diameter d with a flat at
    distance d/2 - flat_depth from the centre on the flat_dir side."""
    r = d / 2.0
    c = cyl(r, h, 0, 0, z0)
    k = box(r - flat_depth, -r - 1, z0 - 1, r + 2, 2 * r + 2, h + 2)
    tool = cut(c, k)
    return move(tool, x, y, 0, rz=flat_dir_deg)


def volume(shape):
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(shape, g)
    return g.Mass()


def centroid(shape):
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(shape, g)
    p = g.CentreOfMass(); return (p.X(), p.Y(), p.Z())


def bbox(shape):
    b = Bnd_Box(); BRepBndLib.Add_s(shape, b, False)
    p0, p1 = b.CornerMin(), b.CornerMax()   # xmin, ymin, zmin, xmax, ymax, zmax
    return (p0.X(), p0.Y(), p0.Z(), p1.X(), p1.Y(), p1.Z())


def is_valid(shape):
    return BRepCheck_Analyzer(shape).IsValid()


def count(shape, kind):
    ex = TopExp_Explorer(shape, {"solid": TopAbs_SOLID, "face": TopAbs_FACE, "edge": TopAbs_EDGE}[kind])
    n = 0
    while ex.More():
        n += 1; ex.Next()
    return n


def solids(shape):
    ex = TopExp_Explorer(shape, TopAbs_SOLID); out = []
    while ex.More():
        out.append(TopoDS.Solid(ex.Current())); ex.Next()
    return out
