"""Renders for PC-18 (printed roller clevis). Run:  xvfb-run -a python3 render_printed_clevis.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "cad"))
sys.path.insert(0, os.path.join(HERE, "..", "test_gearbox"))
import cadquery as cq
import vtk
import params as P, lib
import make_printed_clevis as M
# reuse the vtk helpers of the test-gearbox renderer without running it
src = open(os.path.join(HERE, "..", "test_gearbox", "render_test_gearbox.py")).read()
ns = dict(os=os, vtk=vtk, HERE=HERE); exec(src[src.index("def poly("):src.index("def c(pn)")], ns)
render = ns["render"]
OR, ST, BL, GR, SH = (0.95, 0.55, 0.12), (0.62, 0.62, 0.66), (0.20, 0.30, 0.72), (0.72, 0.72, 0.75), (0.75, 0.68, 0.45)
c = M.clevis()
brg = [lib.ball_bearing_z().rotate((0, 0, 0), (0, 1, 0), 90).translate((dx, 0, M.AX)) for dx in (-P.BRG["B"] / 2 - 0.5, P.BRG["B"] / 2 + 0.5)]
ax = M.axle().rotate((0, 0, 0), (0, 1, 0), 90).translate((-P.RU["w"] / 2, 0, M.AX))
sl = M.sleeves()
shim = lib.box(-M.W / 2, -M.L / 2, M.ZB, M.W / 2, M.L / 2, P.RU["h"])
for y in (-P.RU["bolt_dy"], P.RU["bolt_dy"]): shim = shim.cut(lib.cyl_z(4.5, 0, 50, 0, y))
tube = lib.box(-60, -70, -50, 60, 70, 0)
unit = [(c, OR)] + [(b, BL) for b in brg] + [(ax, GR)] + [(s, ST) for s in sl] + [(shim, SH)]
render(unit + [(tube, (0.45, 0.47, 0.5))], "PC_01_unit_on_tube.png", (-160, -190, 130), zoom=1.3,
       labels=[("PC-18 printed (PETG)", (-17, -30, 18)), ("steel shims 0-3.5 mm", (0, 38, 39)), ("tube running face", (40, -60, 0))])
ex = [(c, OR)] + [(b.translate((0, 0, -45)), BL) for b in brg] + [(ax.translate((-60, 0, 0)), GR)] \
   + [(s.translate((-35 if i == 0 else (35 if i == 1 else 0), 0, 0 if i < 2 else 25)), ST) for i, s in enumerate(sl)] + [(shim.translate((0, 0, 45)), SH)]
render(ex, "PC_02_exploded.png", (-170, -200, 120), zoom=1.1)
cut = c.cut(lib.box(-50, 0, -10, 50, 50, 60))
render([(cut, OR)] + [(b.cut(lib.box(-50, 0, -50, 50, 50, 60)), BL) for b in brg] + [(ax, GR)] + [(s, ST) for s in sl] + [(shim, SH)],
       "PC_03_section.png", (-60, 220, 60), zoom=1.3)
render([(M.print_pose(c), OR)], "PC_04_print_pose.png", (-150, -170, 140), zoom=1.2, labels=[("base face DOWN on the bed, no supports", (0, 0, 40))])
print("renders done")
