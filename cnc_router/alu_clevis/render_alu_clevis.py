"""Renders for AC-18 (aluminium-angle roller clevis). Run:  xvfb-run -a python3 render_alu_clevis.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "cad"))
import cadquery as cq
import vtk
import params as P, lib
import make_alu_clevis as M
# reuse the vtk helpers of the test-gearbox renderer without running it
src = open(os.path.join(HERE, "..", "test_gearbox", "render_test_gearbox.py")).read()
ns = dict(os=os, vtk=vtk, HERE=HERE); exec(src[src.index("def poly("):src.index("def c(pn)")], ns)
render = ns["render"]
AL, AL2, BL, GR, ST = (0.80, 0.82, 0.86), (0.60, 0.66, 0.76), (0.20, 0.30, 0.72), (0.72, 0.72, 0.75), (0.55, 0.55, 0.58)
a, b = M.piece_a(), M.piece_b()
dxs = (-P.BRG["B"] / 2 - 0.5, P.BRG["B"] / 2 + 0.5)
brg = [lib.ball_bearing_z().rotate((0, 0, 0), (0, 1, 0), 90).translate((dx, 0, M.AX)) for dx in dxs]
def spacer(x0):
    return cq.Workplane("YZ").circle(10).circle(5.25).extrude(M.SPACER).translate((x0, 0, M.AX))
sp = [spacer(-M.W / 2 + M.T), spacer(M.W / 2 - M.T - M.SPACER)]
ax = lib.hex_bolt_z(10.0, 40.0, grip=32.0, button=True).rotate((0, 0, 0), (0, 1, 0), 90).translate((-M.W / 2, 0, M.AX))
tube = lib.box(-35, -55, -15, 35, 55, 0)
unit = [(a, AL), (b, AL2)] + [(x, BL) for x in brg] + [(x, ST) for x in sp] + [(ax, GR)]
render(unit + [(tube, (0.45, 0.47, 0.5))], "AC_01_unit_on_tube.png", (-160, -190, 130), zoom=1.5,
       labels=[("piece A", (-16, -40, 46)), ("piece B", (16, 40, 46)), ("tube running face", (25, -50, 0))])
ex = [(a.translate((-30, 0, 0)), AL), (b.translate((30, 0, 0)), AL2)] + [(x.translate((0, 0, -40)), BL) for x in brg] \
   + [(sp[0].translate((-12, 0, -40)), ST), (sp[1].translate((12, 0, -40)), ST), (ax.translate((-70, 0, -40)), GR)]
render(ex, "AC_02_exploded.png", (-170, -200, 120), zoom=1.1)
cut = lambda s: s.cut(lib.box(-60, 0, -60, 60, 60, 60))
render([(cut(a), AL), (cut(b), AL2)] + [(cut(x), BL) for x in brg] + [(cut(x), ST) for x in sp] + [(ax, GR)],
       "AC_03_section.png", (-60, 220, 60), zoom=1.3)
render([(a.translate((-25, 0, 0)), AL), (b.translate((25, 0, 0)), AL2)], "AC_04_pieces.png", (-150, -200, -120), zoom=1.2,
       labels=[("A", (-40, 0, 20)), ("B", (40, 0, 20))])
print("renders done")
