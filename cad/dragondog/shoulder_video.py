"""Stage 8: close-up MP4 of the abduction (shoulder-roll) joint, front-left leg.

    python shoulder_video.py            # -> out/video/DragonDog_shoulder_joint_closeup.mp4
    python shoulder_video.py --preview 5 20 33 45    # PNG stills at these times (out/video/shoulder_preview_*.png)

Same CAD and the same posing code as the assembly (legs.leg_groups / legs.pose_leg). The pod group turns about the
abduction axis (x, through y = Y_A, z = Z_A); the station, servo case, ear bars and the outer 608 races stay put.
Sequence: solid close-up -> station + pod made transparent -> exploded stack along the axis -> re-assembled ->
theta1 sweep -40 .. +30 deg (limits of kinematics.LIMITS) -> section through the axis (horizontal plane z = Z_A)
with the load path -> summary.
"""
import math
import os
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
VOUT = os.path.join(HERE, "out", "video")
MP4 = os.path.join(VOUT, "DragonDog_shoulder_joint_closeup.mp4")
FPS = 30
RW, RH = 1920, 1080
OW, OH = 1280, 720
T_END = 64.0

import animate as A  # noqa: E402  (matrix proxy + helpers)
import params as P  # noqa: E402
import kinematics as K  # noqa: E402

AXP = np.array([0.0, P.Y_A, P.Z_A])        # a point of the abduction axis (leg frame = body frame, FL)
TH_LO, TH_HI = K.LIMITS["theta1"]

# exploded offsets along +x (mm) and labels
STACK = {
    "abd_servo": (0, "MG996R abduction servo (case fixed in the station)"),
    "abd_nut": (28, "M6 nut, captive in the coupler"),
    "abd_coupler": (40, "Coupler: 4 x M2 into the 25T horn"),
    "608a_in": (70, "608 inner bearing"),
    "abd_spacer": (88, "Spacer between inner races (preload 0.1)"),
    "608a_out": (106, "608 outer bearing"),
    "abd_sleeve": (135, "8 mm steel sleeve through both inner races"),
    "POD": (175, "Shoulder pod (hub, hip-pitch servo)"),
    "abd_bolt": (235, "M6 x 30 bolt, head hex-locked in the hub"),
}
POD_KEYS = ("bracket", "hip_cheek", "hip_servo", "hip_ear_screws", "608_hip", "hip_lead_key", "harness_pod")
GLASS = ("F_station", "F_cap", "bracket", "hip_cheek", "hip_servo", "608_hip", "hip_lead_key", "harness_pod",
         "thigh", "knee_servo")


def build_meshes():
    import cadquery as cq
    import legs as L
    t0 = time.time()
    G = L.leg_groups(False)
    shapes = {"F_station": L.abd_station(False), "F_cap": L.abd_cap(False),
              "F_station_joint_screws": L.station_joints()[1]}
    for k, v in G["BODY"].items():
        shapes[k] = v
    for k, v in G["BRACKET"].items():
        shapes[k] = v
    shapes["thigh"] = G["THIGH"]["thigh"]
    shapes["knee_servo"] = G["THIGH"]["knee_servo"]
    meshes, keys, grp = [], [], {}
    for k, s in shapes.items():
        s = s.val() if isinstance(s, cq.Workplane) else s
        vs, ts = s.tessellate(0.08, 0.2)
        meshes.append((np.array([(v.x, v.y, v.z) for v in vs], np.float32), np.array(ts, np.int32)))
        keys.append(k)
        grp[k] = "BODY" if (k in G["BODY"] or k.startswith("F_")) else ("THIGH" if k in ("thigh", "knee_servo")
                                                                       else "BRACKET")
    print(f"meshes {len(meshes)} in {time.time() - t0:.0f} s", flush=True)
    return {"meshes": meshes, "keys": keys, "grp": grp}


# --------------------------------------------------------------------------- timeline
def sstep(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return sstep((t - a) / (b - a))


SEG = [  # (t0, t1, title, subtitle)
    (0, 6, "Shoulder (abduction) joint - front left", "Station, cap and pod as printed; leg at the HOME pose"),
    (6, 10, "Transparent view", "Station, cap and pod become glass: the joint stack is on one axis"),
    (10, 22, "Exploded stack along the abduction axis", "Servo -> coupler (captive M6 nut) -> 608 / spacer / 608 "
     "-> sleeve -> hub -> M6 x 30"),
    (22, 26, "Re-assembled", "Bolt clamps hub + sleeve + inner races + spacer + coupler: one rotating stack"),
    (26, 44, "Motion: theta1 sweep -40 .. +30 deg", "Pod, hub, sleeve, inner races, coupler and horn turn; "
     "station, servo case, outer races stay"),
    (44, 56, "Section through the axis (z = hip height)", "Radial load: hub -> sleeve -> 2 x 608 (11 mm apart) -> "
     "station end wall. Servo spline carries torque only"),
    (56, 64, "Verdict", "Coaxial by construction; no part clashes over -40..+30 deg; recommended stance theta1 = -15"),
]


def theta1(t):
    if t < 26:
        return 0.0
    keys = [(26, 0), (31, TH_LO), (38, TH_HI), (42, -15), (44, -15), (48, -15), (52, 10), (56, -15), (64, -15)]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if a <= t <= b:
            return x + (y - x) * sstep((t - a) / (b - a))
    return -15.0


def explode(t):
    """0 = assembled, 1 = exploded."""
    return ramp(t, 11, 15) * (1 - ramp(t, 19, 23))


def glass(t):
    return ramp(t, 6, 9)


def caption(t):
    for a, b, ti, su in SEG:
        if a <= t < b:
            return ti, su
    return SEG[-1][2], SEG[-1][3]


def camera(t):
    """(focal point, azimuth, elevation, distance)."""
    fp0 = np.array([128.0, 45.0, 22.0])
    if t < 6:
        return fp0, 35 + 20 * sstep(t / 6), 28, 420
    if t < 26:
        f = ramp(t, 10, 13) * (1 - ramp(t, 21, 25))
        return fp0 + np.array([105 * f, 0, -5 * f]), 55 + 10 * f, 28 - 10 * f, 420 + 110 * f
    if t < 44:
        return fp0, 55 - 25 * ramp(t, 26, 44), 25, 400
    if t < 56:
        return np.array([140.0, 62.0, 12.0]), 30 + 40 * ramp(t, 44, 47), 30 + 45 * ramp(t, 44, 47), 470
    return fp0, 60 - 25 * ramp(t, 56, 64), 30, 430


# --------------------------------------------------------------------------- renderer
class R:
    def __init__(self, data):
        import vtk
        from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
        import release as RL
        self.vtk, self.RL, self.d = vtk, RL, data
        ren = vtk.vtkRenderer()
        ren.GradientBackgroundOn()
        ren.SetBackground(0.80, 0.84, 0.88)
        ren.SetBackground2(0.98, 0.98, 0.99)
        ren.SetUseDepthPeeling(1)
        ren.SetMaximumNumberOfPeels(16)
        ren.SetOcclusionRatio(0.05)
        win = vtk.vtkRenderWindow()
        win.SetOffScreenRendering(1)
        win.SetSize(RW, RH)
        win.SetAlphaBitPlanes(1)
        win.SetMultiSamples(0)
        win.AddRenderer(ren)
        lk = vtk.vtkLightKit()
        lk.SetKeyLightIntensity(0.95)
        lk.AddLightsToRenderer(ren)
        self.ren, self.win = ren, win
        self.clip = vtk.vtkPlane()
        self.clip.SetOrigin(0, 0, P.Z_A)
        self.clip.SetNormal(0, 0, -1)                    # keep the half below the axis plane
        self.act = {}
        for k, (v, tri) in zip(data["keys"], data["meshes"]):
            pts = vtk.vtkPoints()
            pts.SetData(numpy_to_vtk(v.astype(np.float64), deep=True))
            cells = np.hstack([np.full((len(tri), 1), 3, np.int64), tri.astype(np.int64)]).ravel()
            ca = vtk.vtkCellArray()
            ca.ImportLegacyFormat(numpy_to_vtkIdTypeArray(cells, deep=True))
            pd = vtk.vtkPolyData()
            pd.SetPoints(pts)
            pd.SetPolys(ca)
            nm = vtk.vtkPolyDataNormals()
            nm.SetInputData(pd)
            nm.SetFeatureAngle(35)
            nm.SplittingOn()
            nm.Update()
            fe = vtk.vtkFeatureEdges()
            fe.SetInputData(pd)
            fe.BoundaryEdgesOff()
            fe.NonManifoldEdgesOff()
            fe.ManifoldEdgesOff()
            fe.FeatureEdgesOn()
            fe.SetFeatureAngle(40)
            fe.Update()
            mp = vtk.vtkPolyDataMapper()
            mp.SetInputData(nm.GetOutput())
            ac = vtk.vtkActor()
            ac.SetMapper(mp)
            col = RL.colour_of(k) if k not in ("F_station", "F_cap") else RL.CARROT
            if k == "abd_spacer":
                col = (0.20, 0.55, 0.85)
            if k == "abd_coupler":
                col = (0.85, 0.30, 0.25)
            pr = ac.GetProperty()
            pr.SetColor(*col)
            pr.SetDiffuse(0.85)
            pr.SetAmbient(0.2)
            pr.SetSpecular(0.35)
            pr.SetSpecularPower(40)
            pr.BackfaceCullingOff()
            em = vtk.vtkPolyDataMapper()
            em.SetInputData(fe.GetOutput())
            em.ScalarVisibilityOff()
            ea = vtk.vtkActor()
            ea.SetMapper(em)
            ea.GetProperty().SetColor(0.05, 0.06, 0.06)
            ea.GetProperty().SetLineWidth(1.4)
            m = vtk.vtkMatrix4x4()
            ac.SetUserMatrix(m)
            ea.SetUserMatrix(m)
            ren.AddActor(ac)
            ren.AddActor(ea)
            c = v.mean(axis=0) if len(v) else np.zeros(3)
            self.act[k] = (ac, ea, m, mp, em, c)
        # axis line
        ls = vtk.vtkLineSource()
        ls.SetPoint1(40, P.Y_A, P.Z_A)
        ls.SetPoint2(420, P.Y_A, P.Z_A)
        lm = vtk.vtkPolyDataMapper()
        lm.SetInputConnection(ls.GetOutputPort())
        self.axis = vtk.vtkActor()
        self.axis.SetMapper(lm)
        self.axis.GetProperty().SetColor(0.85, 0.1, 0.1)
        self.axis.GetProperty().SetLineWidth(3)
        self.axis.GetProperty().SetLineStipplePattern(0xF0F0)
        ren.AddActor(self.axis)
        # labels (exploded view)
        self.lab = {}
        for k, (_, txt) in STACK.items():
            la = vtk.vtkBillboardTextActor3D()
            la.SetInput(txt)
            tp = la.GetTextProperty()
            tp.SetFontSize(22)
            tp.SetColor(0.08, 0.10, 0.12)
            tp.SetBackgroundColor(1, 1, 1)
            tp.SetBackgroundOpacity(0.75)
            tp.SetFrame(1)
            tp.SetFrameColor(0.3, 0.3, 0.3)
            ren.AddActor(la)
            self.lab[k] = la

        def text(x, y, size, bold, col=(0.08, 0.10, 0.12)):
            ta = vtk.vtkTextActor()
            p_ = ta.GetTextProperty()
            p_.SetFontSize(size)
            p_.SetBold(bold)
            p_.SetColor(*col)
            ta.SetDisplayPosition(x, y)
            ren.AddViewProp(ta)
            return ta

        self.title = text(40, RH - 70, 40, 1)
        self.sub = text(40, RH - 115, 26, 0)
        self.info = text(40, 40, 26, 0, (0.15, 0.17, 0.2))
        self.w2i = vtk.vtkWindowToImageFilter()
        self.w2i.SetInput(win)
        self.w2i.SetInputBufferTypeToRGB()
        self.w2i.ReadFrontBufferOff()

    def frame(self, t):
        vtk = self.vtk
        th = theta1(t)
        Rm = A.rot_mat(AXP, (1, 0, 0), th)
        ex = explode(t)
        gl = glass(t)
        sec = t >= 44.5 and t < 56
        for k, (ac, ea, m, mp, em, c) in self.act.items():
            g = self.d["grp"][k]
            M = np.eye(4) if g == "BODY" else Rm.copy()
            sk = "POD" if k in POD_KEYS else k
            off = STACK[sk][0] * ex if sk in STACK else 0.0
            if g == "THIGH":
                off = STACK["POD"][0] * ex
            M = A.trans_mat((off, 0, 0)) @ M
            for r in range(4):
                for cc in range(4):
                    m.SetElement(r, cc, M[r, cc])
            m.Modified()
            op = 1.0
            if k in GLASS:
                op = 1.0 - (0.82 if k in ("F_station", "F_cap") else 0.75) * gl
                if sec and k == "F_station":
                    op = 0.45                                    # section: the cut walls read as walls
            if k in ("thigh", "knee_servo"):
                op = min(op, 1.0 - 0.85 * gl)
            if k == "F_cap":
                op *= 1.0 - 0.6 * gl
            ac.GetProperty().SetOpacity(op)
            ea.SetVisibility(op > 0.6)
            for mm in (mp, em):
                mm.RemoveAllClippingPlanes()
                if sec:
                    mm.AddClippingPlane(self.clip)
            if sk in self.lab:
                la = self.lab[sk]
                vis = ex > 0.85
                la.SetVisibility(vis)
                if vis:
                    i = list(STACK).index(sk)
                    cw = (M @ np.append(c, 1.0))[:3] if sk != "POD" else np.array([150 + off, 60, 40])
                    up = 1 if i % 2 == 0 else -1
                    la.SetPosition(cw[0], P.Y_A, P.Z_A + up * (30 + 15 * (i // 2)))
        self.axis.SetVisibility(gl > 0.5)
        fp, az, el, dist = camera(t)
        cam = self.ren.GetActiveCamera()
        a, e = math.radians(az), math.radians(el)
        cam.SetFocalPoint(*fp)
        cam.SetPosition(*(fp + dist * np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])))
        cam.SetViewUp(0, 0, 1)
        cam.SetViewAngle(30)
        self.ren.ResetCameraClippingRange()
        ti, su = caption(t)
        self.title.SetInput(ti)
        self.sub.SetInput(su)
        tq = 0.0 if t < 26 else th
        self.info.SetInput(f"theta1 = {tq:+5.1f} deg   (limits {TH_LO:+.0f} .. {TH_HI:+.0f})    t = {t:4.1f} s"
                           + ("    |  section plane z = hip axis" if sec else "")
                           + ("    |  exploded" if ex > 0.05 else ""))
        self.win.Render()
        self.w2i.Modified()
        self.w2i.Update()
        from vtk.util.numpy_support import vtk_to_numpy
        img = self.w2i.GetOutput()
        arr = vtk_to_numpy(img.GetPointData().GetScalars()).reshape(RH, RW, -1)[::-1, :, :3]
        return np.ascontiguousarray(arr)


def main():
    os.makedirs(VOUT, exist_ok=True)
    data = build_meshes()
    rr = R(data)
    if "--preview" in sys.argv:
        from vtk import vtkPNGWriter  # noqa: F401
        import vtk
        for ts in sys.argv[sys.argv.index("--preview") + 1:]:
            img = rr.frame(float(ts))
            p = os.path.join(VOUT, f"shoulder_preview_{float(ts):05.1f}.png")
            h, w, _ = img.shape
            from vtk.util.numpy_support import numpy_to_vtk
            vi = vtk.vtkImageData()
            vi.SetDimensions(w, h, 1)
            vi.GetPointData().SetScalars(numpy_to_vtk(img[::-1].reshape(-1, 3), deep=True))
            wr = vtk.vtkPNGWriter()
            wr.SetFileName(p)
            wr.SetInputData(vi)
            wr.Write()
            print("preview", p)
        return
    n = int(T_END * FPS)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{RW}x{RH}", "-r", str(FPS), "-i", "-", "-vf", f"scale={OW}:{OH}:flags=lanczos",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", MP4],
                          stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(n):
        ff.stdin.write(rr.frame(i / FPS).tobytes())
        if i % 150 == 0:
            print(f"frame {i}/{n} ({(time.time() - t0) / (i + 1):.2f} s/frame)", flush=True)
    ff.stdin.close()
    ff.wait()
    print("video", MP4, f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
