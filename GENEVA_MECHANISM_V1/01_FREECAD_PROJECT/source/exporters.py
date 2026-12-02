"""File writers: STEP (XCAF, named/coloured, true assemblies), STL, 3MF, DXF
(true lines/arcs from planar sections) and FreeCAD .FCStd documents."""
import io
import math
import os
import zipfile
from xml.sax.saxutils import quoteattr

from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFApp import XCAFApp_Application
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorGen, XCAFDoc_ColorSurf
from OCP.TDataStd import TDataStd_Name
from OCP.TopLoc import TopLoc_Location
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCP.STEPCAFControl import STEPCAFControl_Writer, STEPCAFControl_Reader
from OCP.STEPControl import STEPControl_AsIs
from OCP.Interface import Interface_Static
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.StlAPI import StlAPI_Writer
from OCP.BRepTools import BRepTools
from OCP.BRep import BRep_Builder
from OCP.TopoDS import TopoDS_Shape
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln, gp_Pnt, gp_Dir
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_EDGE, TopAbs_REVERSED
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.GeomAbs import GeomAbs_Line, GeomAbs_Circle
from OCP.GCPnts import GCPnts_QuasiUniformDeflection

import params as P


# ------------------------------------------------------------------ STEP
def _new_doc():
    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    XCAFApp_Application.GetApplication_s().InitDocument(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    return doc, st, ct


def _write_doc(doc, path):
    Interface_Static.SetCVal_s("write.step.schema", "AP214IS")
    Interface_Static.SetCVal_s("write.step.unit", "MM")
    Interface_Static.SetCVal_s("write.step.product.name", "GENEVA_MECHANISM_V1")
    w = STEPCAFControl_Writer()
    w.SetNameMode(True); w.SetColorMode(True)
    w.Transfer(doc, STEPControl_AsIs)
    assert int(w.Write(path)) == 1, path   # IFSelect_RetDone


def _color(rgb):
    return Quantity_Color(rgb[0], rgb[1], rgb[2], Quantity_TOC_RGB)


def write_step_part(shape, name, rgb, path):
    doc, st, ct = _new_doc()
    lab = st.AddShape(shape, False)
    TDataStd_Name.Set_s(lab, TCollection_ExtendedString(name))
    ct.SetColor(lab, _color(rgb), XCAFDoc_ColorGen)
    _write_doc(doc, path)


def write_step_assembly(top_name, items, path):
    """items: list of (instance_name, proto_key, proto_name, proto_shape, trsf, rgb).
    Writes a true STEP assembly - each prototype stored once, instanced."""
    doc, st, ct = _new_doc()
    assy = st.NewShape()
    TDataStd_Name.Set_s(assy, TCollection_ExtendedString(top_name))
    protos = {}
    for inst_name, key, proto_name, shape, trsf, rgb in items:
        if key not in protos:
            lab = st.AddShape(shape, False)
            TDataStd_Name.Set_s(lab, TCollection_ExtendedString(proto_name))
            ct.SetColor(lab, _color(rgb), XCAFDoc_ColorGen)
            protos[key] = lab
        comp = st.AddComponent(assy, protos[key], TopLoc_Location(trsf))
        TDataStd_Name.Set_s(comp, TCollection_ExtendedString(inst_name))
    st.UpdateAssemblies()
    _write_doc(doc, path)


def read_step(path):
    """Read back a STEP file; returns (number of free shapes, compound shape)."""
    from OCP.STEPControl import STEPControl_Reader
    r = STEPControl_Reader()
    assert int(r.ReadFile(path)) == 1
    r.TransferRoots()
    return r.NbShapes(), r.OneShape()


# ------------------------------------------------------------------ STL / 3MF
def mesh(shape, lin=0.02, ang=0.1):
    m = BRepMesh_IncrementalMesh(shape, lin, False, ang, True)
    m.Perform()
    return shape


def write_stl(shape, path, lin=0.02, ang=0.1):
    mesh(shape, lin, ang)
    w = StlAPI_Writer(); w.ASCIIMode = False
    assert w.Write(shape, path), path


def write_3mf(stl_path, path, name):
    import trimesh
    m = trimesh.load(stl_path, force="mesh")
    m.metadata["name"] = name
    data = trimesh.exchange.threemf.export_3MF(m)
    with open(path, "wb") as f:
        f.write(data)


# ------------------------------------------------------------------ DXF
def section_edges(shape, z):
    sec = BRepAlgoAPI_Section(shape, gp_Pln(gp_Pnt(0, 0, z), gp_Dir(0, 0, 1)))
    sec.Build()
    ex = TopExp_Explorer(sec.Shape(), TopAbs_EDGE)
    out = []
    while ex.More():
        out.append(TopoDS.Edge(ex.Current())); ex.Next()
    return out


def edge_to_entities(e):
    """Return list of ('line', p0, p1) | ('circle', c, r) | ('arc', c, r, a0, a1) | ('poly', pts)."""
    c = BRepAdaptor_Curve(e)
    t0, t1 = c.FirstParameter(), c.LastParameter()
    typ = c.GetType()
    if typ == GeomAbs_Line:
        p0, p1 = c.Value(t0), c.Value(t1)
        return [("line", (p0.X(), p0.Y()), (p1.X(), p1.Y()))]
    if typ == GeomAbs_Circle:
        circ = c.Circle()
        ctr = circ.Location(); r = circ.Radius()
        if abs((t1 - t0) - 2 * math.pi) < 1e-7:
            return [("circle", (ctr.X(), ctr.Y()), r)]
        pa, pb = c.Value(t0), c.Value(t1)
        a0 = math.degrees(math.atan2(pa.Y() - ctr.Y(), pa.X() - ctr.X()))
        a1 = math.degrees(math.atan2(pb.Y() - ctr.Y(), pb.X() - ctr.X()))
        if circ.Axis().Direction().Z() < 0:      # clockwise in plan -> swap for DXF (CCW)
            a0, a1 = a1, a0
        return [("arc", (ctr.X(), ctr.Y()), r, a0, a1)]
    disc = GCPnts_QuasiUniformDeflection(c, 0.005, t0, t1)
    pts = [(disc.Value(i).X(), disc.Value(i).Y()) for i in range(1, disc.NbPoints() + 1)]
    return [("poly", pts)]


def write_dxf(path, layers, title):
    """layers: list of (layer_name, colour_index, shape_or_None, z, extra_entities)."""
    import ezdxf
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    doc.header["$INSUNITS"] = 4
    msp = doc.modelspace()
    n = 0
    for lname, col, shape, z, extra in layers:
        doc.layers.add(lname, color=col)
        ents = []
        if shape is not None:
            for e in section_edges(shape, z):
                ents += edge_to_entities(e)
        ents += extra or []
        for ent in ents:
            a = {"layer": lname}
            if ent[0] == "line":
                msp.add_line(ent[1], ent[2], dxfattribs=a)
            elif ent[0] == "circle":
                msp.add_circle(ent[1], ent[2], dxfattribs=a)
            elif ent[0] == "arc":
                msp.add_arc(ent[1], ent[2], ent[3], ent[4], dxfattribs=a)
            elif ent[0] == "poly":
                msp.add_lwpolyline(ent[1], dxfattribs=a)
            elif ent[0] == "text":
                msp.add_text(ent[2], height=ent[3], dxfattribs=a).set_placement(ent[1])
            n += 1
    doc.layers.add("TITLE", color=7)
    doc.saveas(path)
    return n


# ------------------------------------------------------------------ FreeCAD FCStd
def _brep_bytes(shape):
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".brp", delete=False) as f:
        tmp = f.name
    BRepTools.Write_s(shape, tmp)
    data = open(tmp, "rb").read()
    os.unlink(tmp)
    return data


def _quat_from_trsf(trsf):
    q = trsf.GetRotation()
    return q.X(), q.Y(), q.Z(), q.W()


def _placement_xml(trsf):
    if trsf is None:
        px = py = pz = 0.0; qx = qy = qz = 0.0; qw = 1.0
    else:
        v = trsf.TranslationPart(); px, py, pz = v.X(), v.Y(), v.Z()
        qx, qy, qz, qw = _quat_from_trsf(trsf)
    ang = 2.0 * math.acos(max(-1.0, min(1.0, qw)))
    s = math.sqrt(max(0.0, 1.0 - qw * qw))
    ox, oy, oz = (qx / s, qy / s, qz / s) if s > 1e-12 else (0.0, 0.0, 1.0)
    f = lambda x: "%.12f" % x
    return (f'<PropertyPlacement Px="{f(px)}" Py="{f(py)}" Pz="{f(pz)}" Q0="{f(qx)}" Q1="{f(qy)}" '
            f'Q2="{f(qz)}" Q3="{f(qw)}" A="{f(ang)}" Ox="{f(ox)}" Oy="{f(oy)}" Oz="{f(oz)}"/>')


def _str_prop(name, value):
    return (f'                <Property name="{name}" type="App::PropertyString">\n'
            f'                    <String value={quoteattr(value)}/>\n                </Property>\n')


def write_fcstd(path, doc_label, objects, groups=None, comment=""):
    """objects: list of dict(name, label, shape, trsf, rgb).  Shapes are stored
    in their LOCAL frame and positioned with the FreeCAD Placement property,
    exactly as a FreeCAD Part::Feature does.  groups: list of (name, label, [object names])."""
    groups = groups or []
    names = [o["name"] for o in objects] + [g[0] for g in groups]
    assert len(set(names)) == len(names)
    xo = io.StringIO()
    xo.write("<?xml version='1.0' encoding='utf-8'?>\n")
    xo.write("<!--\n FreeCAD Document, see https://www.freecad.org for more information...\n-->\n")
    xo.write('<Document SchemaVersion="4" ProgramVersion="0.21R33771 (Git)" FileVersion="1">\n')
    xo.write('    <Properties Count="4" TransientCount="0">\n')
    xo.write(_str_prop("Comment", comment).replace("                ", "        ", 1))
    xo.write(_str_prop("Company", "").replace("                ", "        ", 1))
    xo.write(_str_prop("Label", doc_label).replace("                ", "        ", 1))
    xo.write(_str_prop("LastModifiedBy", "build_all.py").replace("                ", "        ", 1))
    xo.write('    </Properties>\n')
    xo.write(f'    <Objects Count="{len(names)}" Dependencies="1">\n')
    for o in objects:
        xo.write(f'        <ObjectDeps Name="{o["name"]}" Count="0"/>\n')
    for gname, glabel, members in groups:
        xo.write(f'        <ObjectDeps Name="{gname}" Count="{len(members)}">\n')
        for m in members:
            xo.write(f'            <Dep Name="{m}"/>\n')
        xo.write('        </ObjectDeps>\n')
    oid = 1
    for o in objects:
        xo.write(f'        <Object type="Part::Feature" name="{o["name"]}" id="{oid}" />\n'); oid += 1
    for gname, glabel, members in groups:
        xo.write(f'        <Object type="App::DocumentObjectGroup" name="{gname}" id="{oid}" />\n'); oid += 1
    xo.write('    </Objects>\n')
    xo.write(f'    <ObjectData Count="{len(names)}">\n')
    files = {}
    for o in objects:
        fn = f'{o["name"]}.Shape.brp'
        files[fn] = _brep_bytes(o["shape"])
        xo.write(f'        <Object name="{o["name"]}">\n            <Properties Count="3" TransientCount="0">\n')
        xo.write(_str_prop("Label", o["label"]))
        xo.write('                <Property name="Placement" type="App::PropertyPlacement">\n'
                 f'                    {_placement_xml(o.get("trsf"))}\n                </Property>\n')
        xo.write('                <Property name="Shape" type="Part::PropertyPartShape">\n'
                 f'                    <Part file="{fn}"/>\n                </Property>\n')
        xo.write('            </Properties>\n        </Object>\n')
    for gname, glabel, members in groups:
        xo.write(f'        <Object name="{gname}">\n            <Properties Count="2" TransientCount="0">\n')
        xo.write('                <Property name="Group" type="App::PropertyLinkList">\n'
                 f'                    <LinkList count="{len(members)}">\n')
        for m in members:
            xo.write(f'                        <Link value="{m}"/>\n')
        xo.write('                    </LinkList>\n                </Property>\n')
        xo.write(_str_prop("Label", glabel))
        xo.write('            </Properties>\n        </Object>\n')
    xo.write('    </ObjectData>\n</Document>\n')

    # GuiDocument: colours + visibility
    xg = io.StringIO()
    xg.write("<?xml version='1.0' encoding='utf-8'?>\n")
    xg.write('<Document SchemaVersion="1" HasExpansion="0">\n')
    xg.write(f'    <ViewProviderData Count="{len(names)}">\n')
    for o in objects:
        r, g, b = o["rgb"]
        packed = (int(r * 255) << 24) | (int(g * 255) << 16) | (int(b * 255) << 8)
        xg.write(f'        <ViewProvider name="{o["name"]}" expanded="0">\n'
                 '            <Properties Count="2" TransientCount="0">\n'
                 '                <Property name="ShapeColor" type="App::PropertyColor">\n'
                 f'                    <PropertyColor value="{packed}"/>\n                </Property>\n'
                 '                <Property name="Visibility" type="App::PropertyBool">\n'
                 '                    <Bool value="true"/>\n                </Property>\n'
                 '            </Properties>\n        </ViewProvider>\n')
    for gname, glabel, members in groups:
        xg.write(f'        <ViewProvider name="{gname}" expanded="1">\n'
                 '            <Properties Count="1" TransientCount="0">\n'
                 '                <Property name="Visibility" type="App::PropertyBool">\n'
                 '                    <Bool value="true"/>\n                </Property>\n'
                 '            </Properties>\n        </ViewProvider>\n')
    xg.write('    </ViewProviderData>\n    <Camera settings=""/>\n</Document>\n')

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("Document.xml", xo.getvalue())
        z.writestr("GuiDocument.xml", xg.getvalue())
        for fn, data in files.items():
            z.writestr(fn, data)


def verify_fcstd(path):
    """Structural verification: XML parses, every referenced .brp exists and
    re-loads as a valid OCC shape.  Returns (n_objects, total_volume)."""
    import xml.etree.ElementTree as ET
    from cadkit import volume, is_valid
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("Document.xml"))
        ET.fromstring(z.read("GuiDocument.xml"))
        parts = root.findall(".//Part")
        tot = 0.0
        import tempfile
        for p in parts:
            data = z.read(p.get("file"))
            with tempfile.NamedTemporaryFile(suffix=".brp", delete=False) as f:
                f.write(data); tmp = f.name
            s = TopoDS_Shape(); BRepTools.Read_s(s, tmp, BRep_Builder()); os.unlink(tmp)
            assert not s.IsNull() and is_valid(s), p.get("file")
            tot += volume(s)
    return len(parts), tot
