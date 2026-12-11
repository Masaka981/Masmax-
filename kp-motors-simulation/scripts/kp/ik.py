"""Small numeric inverse kinematics for the generic 6-axis robot in equipment.robot().
Solves joints 1-3 for tip position; joint 5 keeps the torch pointing down at ~45 deg."""
import math
from mathutils import Matrix, Vector


def _fk(root_loc, root_rz, a):
    a1, a2, a3, a5 = a
    M = Matrix.Translation(root_loc) @ Matrix.Rotation(root_rz, 4, "Z")
    M = M @ Matrix.Translation((0, 0, 0.7)) @ Matrix.Rotation(a1, 4, "Z")
    M = M @ Matrix.Translation((0.12, 0, 0.35)) @ Matrix.Rotation(a2, 4, "Y")
    M = M @ Matrix.Translation((0, 0, 0.68)) @ Matrix.Rotation(a3, 4, "Y")
    M = M @ Matrix.Translation((0.12, 0, 0.08))
    M = M @ Matrix.Translation((0.64, 0, 0)) @ Matrix.Rotation(a5, 4, "Y")
    M = M @ Matrix.Translation((0.08, 0, 0))
    return M @ Vector((0.37, 0, -0.15))


def solve(root_loc, root_rz, target, guess=(0.0, 0.3, 1.2), iters=300):
    target = Vector(target)
    root_loc = Vector(root_loc)
    # base yaw directly from geometry
    d = target - root_loc
    a1 = math.atan2(d.y, d.x) - root_rz
    a2, a3 = guess[1], guess[2]

    def a5_of(a2, a3):
        # keep tool roughly 50 deg below horizontal: total pitch about Y
        return 0.9 - (a2 + a3) + math.pi / 2 - math.pi / 2

    def err(a2, a3, a1):
        p = _fk(root_loc, root_rz, (a1, a2, a3, a5_of(a2, a3)))
        return (p - target).length

    step = 0.2
    best = err(a2, a3, a1)
    for _ in range(iters):
        improved = False
        for da2, da3, da1 in ((step, 0, 0), (-step, 0, 0), (0, step, 0), (0, -step, 0), (0, 0, step * 0.3), (0, 0, -step * 0.3)):
            e = err(a2 + da2, a3 + da3, a1 + da1)
            if e < best:
                best, a2, a3, a1 = e, a2 + da2, a3 + da3, a1 + da1
                improved = True
        if not improved:
            step *= 0.5
            if step < 1e-4:
                break
    return (a1, a2, a3, a5_of(a2, a3)), best


def key_robot(R, frame, target, guess=None):
    """Key joints of robot dict R so the torch tip reaches 'target' at 'frame'."""
    root = R["root"]
    g = guess or (0.0, R["j2"].rotation_euler.y or 0.3, R["j3"].rotation_euler.y or 1.2)
    (a1, a2, a3, a5), e = solve(root.location, root.rotation_euler.z, target, g)
    R["j1"].rotation_euler = (0, 0, a1); R["j1"].keyframe_insert("rotation_euler", frame=frame)
    R["j2"].rotation_euler = (0, a2, 0); R["j2"].keyframe_insert("rotation_euler", frame=frame)
    R["j3"].rotation_euler = (0, a3, 0); R["j3"].keyframe_insert("rotation_euler", frame=frame)
    R["j5"].rotation_euler = (0, a5, 0); R["j5"].keyframe_insert("rotation_euler", frame=frame)
    return e
