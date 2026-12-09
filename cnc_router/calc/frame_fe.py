"""Minimal 3D linear frame finite-element solver (Euler-Bernoulli, 6 DOF/node).
Used to check the base frame and the gantry as connected structures."""
import numpy as np

class Frame:
    def __init__(self):
        self.nodes, self.elems, self.fixed, self.loads = [], [], {}, {}
    def node(self, x, y, z):
        for i, n in enumerate(self.nodes):
            if abs(n[0]-x) < 1e-6 and abs(n[1]-y) < 1e-6 and abs(n[2]-z) < 1e-6:
                return i
        self.nodes.append((x, y, z)); return len(self.nodes) - 1
    def beam(self, a, b, E, G, A, Iy, Iz, J, name="", nseg=1, up=(0, 0, 1)):
        """Add member from node a to b split into nseg elements. Iy: about local y (horizontal), Iz about local z."""
        pa, pb = np.array(self.nodes[a]), np.array(self.nodes[b])
        prev = a
        for k in range(1, nseg + 1):
            n = b if k == nseg else self.node(*(pa + (pb - pa) * k / nseg))
            self.elems.append(dict(i=prev, j=n, E=E, G=G, A=A, Iy=Iy, Iz=Iz, J=J, name=name, up=up))
            prev = n
    def fix(self, n, dofs=(0, 1, 2, 3, 4, 5)):
        self.fixed.setdefault(n, set()).update(dofs)
    def load(self, n, F):
        self.loads[n] = np.array(F, float) + self.loads.get(n, 0)
    @staticmethod
    def _k_local(L, E, G, A, Iy, Iz, J):
        k = np.zeros((12, 12))
        EA, GJ = E*A/L, G*J/L
        k[0,0]=k[6,6]=EA; k[0,6]=k[6,0]=-EA
        k[3,3]=k[9,9]=GJ; k[3,9]=k[9,3]=-GJ
        for (v, th, I, s) in ((1, 5, Iz, 1), (2, 4, Iy, -1)):
            a = 12*E*I/L**3; b = 6*E*I/L**2; c = 4*E*I/L; d = 2*E*I/L
            idx = [v, th, v+6, th+6]
            m = np.array([[a, s*b, -a, s*b], [s*b, c, -s*b, d], [-a, -s*b, a, -s*b], [s*b, d, -s*b, c]])
            for p in range(4):
                for q in range(4):
                    k[idx[p], idx[q]] += m[p, q]
        return k
    def _T(self, e):
        pi, pj = np.array(self.nodes[e["i"]]), np.array(self.nodes[e["j"]])
        ex = (pj - pi); L = np.linalg.norm(ex); ex /= L
        up = np.array(e["up"], float)
        if abs(np.dot(up, ex)) > 0.99: up = np.array([1.0, 0, 0]) if abs(ex[0]) < 0.9 else np.array([0, 1.0, 0])
        ey = np.cross(up, ex); ey /= np.linalg.norm(ey); ez = np.cross(ex, ey)
        R = np.vstack([ex, ey, ez]); T = np.zeros((12, 12))
        for k in range(4): T[3*k:3*k+3, 3*k:3*k+3] = R
        return T, L
    def solve(self):
        n = len(self.nodes); K = np.zeros((6*n, 6*n)); F = np.zeros(6*n)
        for e in self.elems:
            T, L = self._T(e)
            kg = T.T @ self._k_local(L, e["E"], e["G"], e["A"], e["Iy"], e["Iz"], e["J"]) @ T
            dof = [6*e["i"]+r for r in range(6)] + [6*e["j"]+r for r in range(6)]
            K[np.ix_(dof, dof)] += kg
        for nd, f in self.loads.items(): F[6*nd:6*nd+6] += f
        fixed = sorted(6*nd+d for nd, ds in self.fixed.items() for d in ds)
        free = np.setdiff1d(np.arange(6*n), fixed)
        u = np.zeros(6*n); u[free] = np.linalg.solve(K[np.ix_(free, free)], F[free])
        self.u = u.reshape(n, 6); return self.u
