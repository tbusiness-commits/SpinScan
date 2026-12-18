"""Frame model of the whole scanner for sway and bounce: 3D beam elements,
springs for bearings, belts and rail blocks, tension-only stays treated as
pretensioned truss members, lumped masses. Gives the natural frequencies,
the mic-tip stiffness and a settle-time estimate at a pose.

Everything is in N, mm, tonne (so N/mm and kg give consistent units:
mass in tonne = kg / 1000, frequencies in Hz come out of sqrt(K/M)/2pi
with K in N/mm and M in tonne).

The section properties come from the modelled profile sections (slightly
stiffer than the real extrusions, which have more internal voids), the
torsion constants from a finite-difference solve of the same sections.
Joint stiffnesses (rail blocks, bearings in printed housings, plywood disc,
stay anchors) are estimates: run() reports a low/nominal/high band.
"""
from dataclasses import dataclass, field
import math
import numpy as np
from scipy.linalg import eigh

from .params import Design

E_AL, G_AL, RHO_AL = 69000.0, 26000.0, 2.7e-9
E_ST, G_ST, RHO_ST = 205000.0, 80000.0, 7.85e-9
E_PLY, G_PLY, RHO_PLY = 9000.0, 600.0, 0.68e-9

# (A, I weak, I strong, J) mm^2, mm^4. T-slot values from the item Profile 8
# data sheets (40x40 and 80x40 standard, natural); V-slot from the modelled sections.
SEC = {
    "4080s8": (1676.0, 268700.0, 1011900.0, 188300.0),
    "4040s8": (916.0, 139600.0, 139600.0, 18800.0),
    "2020": (174.0, 7282.0, 7282.0, 607.0),
    "2080": (1014.0, 31372.0, 466098.0, 32434.0),     # Ixx: bending in the 20 mm (vertical) direction when flat
    "4040": (1120.0, 124134.0, 124134.0, 116868.0),
    "4080s40": (2074.0, 291175.0, 992133.0, 250000.0),  # 40-series slot 8, flat: J estimated
}


def rod(d):
    return (math.pi * d * d / 4, math.pi * d ** 4 / 64, math.pi * d ** 4 / 64, math.pi * d ** 4 / 32)


def tube(do, di):
    A = math.pi * (do ** 2 - di ** 2) / 4
    I = math.pi * (do ** 4 - di ** 4) / 64
    return (A, I, I, 2 * I)


@dataclass
class Frame:
    xyz: list = field(default_factory=list)
    names: dict = field(default_factory=dict)
    beams: list = field(default_factory=list)      # (i, j, E, G, A, Iy, Iz, J, rho, ref)
    springs: list = field(default_factory=list)    # (i, j or -1, 6-vector k in global axes)
    trusses: list = field(default_factory=list)    # (i, j, EA)
    masses: dict = field(default_factory=dict)     # i -> [m, Ix, Iy, Iz]
    fixed: set = field(default_factory=set)

    def node(self, name, p):
        self.names[name] = len(self.xyz)
        self.xyz.append(np.array(p, float))
        return self.names[name]

    def n(self, name):
        return self.names[name]

    def beam(self, a, b, E, G, sec, rho, ref=(0, 0, 1), nseg=1):
        """Beam a->b split into nseg elements. sec = (A, Iy, Iz, J): Iy bends
        about local y (= ref x axis), Iz about local z."""
        A, Iy, Iz, J = sec
        ia, ib = self.n(a), self.n(b)
        pa, pb = self.xyz[ia], self.xyz[ib]
        prev = ia
        for k in range(1, nseg + 1):
            if k < nseg:
                cur = self.node(f"{a}>{b}#{k}", pa + (pb - pa) * k / nseg)
            else:
                cur = ib
            self.beams.append((prev, cur, E, G, A, Iy, Iz, J, rho, np.array(ref, float)))
            prev = cur

    def rigid(self, a, b):
        self.beam(a, b, E_ST * 5, G_ST * 5, rod(80.0), 0.0)

    def mass(self, name, m_kg, I_kgm2=(0, 0, 0)):
        i = self.n(name)
        cur = self.masses.setdefault(i, [0.0, 0.0, 0.0, 0.0])
        cur[0] += m_kg / 1000.0
        for k in range(3):
            cur[k + 1] += I_kgm2[k] * 1000.0      # kg m^2 -> tonne mm^2

    def spring(self, a, b, k6):
        self.springs.append((self.n(a), -1 if b is None else self.n(b), np.array(k6, float)))

    # ------------------------------------------------------------------
    def assemble(self):
        N = len(self.xyz)
        K = np.zeros((6 * N, 6 * N))
        M = np.zeros((6 * N, 6 * N))
        for i, j, E, G, A, Iy, Iz, J, rho, ref in self.beams:
            ke, T, L = _beam_k(self.xyz[i], self.xyz[j], E, G, A, Iy, Iz, J, ref)
            kg = T.T @ ke @ T
            idx = np.r_[6 * i:6 * i + 6, 6 * j:6 * j + 6]
            K[np.ix_(idx, idx)] += kg
            m = rho * A * L
            for n_ in (i, j):
                for k in range(3):
                    M[6 * n_ + k, 6 * n_ + k] += m / 2
                for k in range(3, 6):
                    M[6 * n_ + k, 6 * n_ + k] += m / 2 * (L * L / 24 + (Iy + Iz) / (2 * A))
        for i, j, EA in self.trusses:
            d = self.xyz[j] - self.xyz[i]
            L = np.linalg.norm(d)
            u = d / L
            kk = EA / L * np.outer(u, u)
            for a_, b_, s in ((i, i, 1), (j, j, 1), (i, j, -1), (j, i, -1)):
                K[6 * a_:6 * a_ + 3, 6 * b_:6 * b_ + 3] += s * kk
        for i, j, k6 in self.springs:
            for k in range(6):
                if k6[k] == 0:
                    continue
                K[6 * i + k, 6 * i + k] += k6[k]
                if j >= 0:
                    K[6 * j + k, 6 * j + k] += k6[k]
                    K[6 * i + k, 6 * j + k] -= k6[k]
                    K[6 * j + k, 6 * i + k] -= k6[k]
        for i, (m, ix, iy, iz) in self.masses.items():
            for k in range(3):
                M[6 * i + k, 6 * i + k] += m
            for k, v in enumerate((ix, iy, iz)):
                M[6 * i + 3 + k, 6 * i + 3 + k] += v
        free = np.array([q for q in range(6 * N) if q not in self.fixed])
        return K, M, free


def _beam_k(p1, p2, E, G, A, Iy, Iz, J, ref):
    d = p2 - p1
    L = np.linalg.norm(d)
    ex = d / L
    r = ref - np.dot(ref, ex) * ex
    if np.linalg.norm(r) < 1e-6:
        r = np.array([1.0, 0, 0]) - ex[0] * ex
        if np.linalg.norm(r) < 1e-6:
            r = np.array([0, 1.0, 0]) - ex[1] * ex
    ez = r / np.linalg.norm(r)
    ey = np.cross(ez, ex)
    R = np.vstack([ex, ey, ez])
    T = np.zeros((12, 12))
    for k in range(4):
        T[3 * k:3 * k + 3, 3 * k:3 * k + 3] = R
    k = np.zeros((12, 12))
    EA, GJ = E * A / L, G * J / L
    k[0, 0] = k[6, 6] = EA; k[0, 6] = k[6, 0] = -EA
    k[3, 3] = k[9, 9] = GJ; k[3, 9] = k[9, 3] = -GJ
    # bending in local xy plane (about z): Iz
    a = E * Iz / L ** 3
    for (p, q, v) in ((1, 1, 12), (1, 5, 6 * L), (1, 7, -12), (1, 11, 6 * L), (5, 5, 4 * L * L), (5, 7, -6 * L),
                      (5, 11, 2 * L * L), (7, 7, 12), (7, 11, -6 * L), (11, 11, 4 * L * L)):
        k[p, q] = k[q, p] = a * v
    # bending in local xz plane (about y): Iy
    b = E * Iy / L ** 3
    for (p, q, v) in ((2, 2, 12), (2, 4, -6 * L), (2, 8, -12), (2, 10, -6 * L), (4, 4, 4 * L * L), (4, 8, 6 * L),
                      (4, 10, 2 * L * L), (8, 8, 12), (8, 10, 6 * L), (10, 10, 4 * L * L)):
        k[p, q] = k[q, p] = b * v
    return k, T, L


# --------------------------------------------------------------------------
@dataclass
class Joints:
    """Joint stiffness estimates, N/mm and N.mm/rad."""
    bearing_radial: float = 2.0e4        # 6008 in a printed PETG housing
    disc_scale: float = 1.0              # plywood disc bending/twist multiplier
    block: float = 3.0e4                 # one HGH15CA block incl. rail screws into T-nuts, N/mm
    block_roll: float = 5.0e7            # its roll / pitch / yaw stiffness, N.mm/rad
    stay_anchor: float = 3000.0          # eye bolt on the 6 mm upper plate, series with each rope
    phi_belt_ea: float = 31500.0         # GT2 10 mm: 18,000 lbf/in/in per inch width (Gates)
    r_belt_ea: float = 18900.0           # GT2 6 mm
    rope_ea: float = 7.5e5               # 4 mm 7x19 stainless: ~7.5 mm^2 metal x 100 GPa


def BRACES(d, R):
    """Brace foot points on the R plate (see assembly)."""
    return []          # no braces: tested, they add only 2 to 6 % (see build notes)


def build_frame(d: Design, R=700.0, Zb=1140.0, j: Joints = None):
    j = j or Joints()
    f = Frame()
    b, c, a, h, r, z = d.base, d.column, d.arm, d.hub, d.r, d.z
    # ---------------- base cross: 4080 (40 series), feet pinned
    zc = b.cross_bottom + b.prof_h / 2
    s4080 = SEC["4080s40"]
    sec_long = (s4080[0], s4080[1], s4080[2], s4080[3])
    for nm, p in (("c0", (0, 0, zc)),):
        f.node(nm, p)
    arms = {"+x": (1, 0), "-x": (-1, 0), "+y": (0, 1), "-y": (0, -1)}
    foot = b.cross_len / 2 - 40
    for k, (ux, uy) in arms.items():
        f.node(f"plate{k}", (ux * 150, uy * 150, zc))
        f.node(f"ball{k}", (ux * b.ballast_r, uy * b.ballast_r, zc))
        f.node(f"foot{k}", (ux * foot, uy * foot, zc))
        f.node(f"end{k}", (ux * b.cross_len / 2, uy * b.cross_len / 2, zc))
        f.rigid("c0", f"plate{k}")                       # steel plate + profile overlap: stiff
        f.beam(f"plate{k}", f"ball{k}", E_AL, G_AL, sec_long, RHO_AL, ref=(0, 0, 1), nseg=3)
        f.beam(f"ball{k}", f"foot{k}", E_AL, G_AL, sec_long, RHO_AL, nseg=2)
        f.beam(f"foot{k}", f"end{k}", E_AL, G_AL, sec_long, RHO_AL)
        fi = f.n(f"foot{k}")
        f.fixed |= {6 * fi, 6 * fi + 1, 6 * fi + 2}
        if k != "-x":
            f.mass(f"ball{k}", 4.54)
    f.mass("ball-x", 2.5)                                 # electronics enclosure (the supply sits on the floor)
    f.mass("c0", 3.6)                                     # steel base plate
    # ---------------- post (40 mm steel) and drive plate on 4 standoffs
    z0 = d.column_bottom
    zl = d.disc_bottom + h.bearing_w / 2
    zu = h.upper_plate_bottom + h.upper_plate_t - h.housing_body_h + h.bearing_w / 2
    zs = d.neck_top
    f.node("p0", (0, 0, z0)); f.rigid("c0", "p0")
    f.node("pdrv", (0, 0, c.collar_bottom))
    f.node("pl", (0, 0, zl)); f.node("pu", (0, 0, zu)); f.node("ps", (0, 0, zs))
    sp = tube(c.post_dia, c.post_bore) if c.post_bore else rod(c.post_dia)
    f.beam("p0", "pdrv", E_ST, G_ST, sp, RHO_ST, ref=(1, 0, 0), nseg=2)
    f.beam("pdrv", "pl", E_ST, G_ST, sp, RHO_ST, ref=(1, 0, 0))
    f.beam("pl", "pu", E_ST, G_ST, sp, RHO_ST, ref=(1, 0, 0), nseg=6)
    f.beam("pu", "ps", E_ST, G_ST, sp, RHO_ST, ref=(1, 0, 0), nseg=2)
    from .holes import standoff_xy
    for k, (x, y) in enumerate(standoff_xy(d)):
        f.node(f"sb{k}", (x, y, z0)); f.node(f"st{k}", (x, y, c.collar_bottom))
        f.rigid("c0", f"sb{k}"); f.rigid("pdrv", f"st{k}")
        f.beam(f"sb{k}", f"st{k}", E_AL, G_AL, rod(20.0), RHO_AL, ref=(1, 0, 0), nseg=2)
    f.mass("pdrv", 1.3 + 2.6)                             # drive plate + PHI motor
    # speaker on the seat: rigid, mass and inertia at its centre
    sk = d.speaker
    f.node("spk", (0, 0, sk.centre_z)); f.rigid("ps", "spk")
    Ixy = sk.mass_kg * ((sk.height / 1000) ** 2 + (sk.depth / 1000) ** 2) / 12
    Iz = sk.mass_kg * ((sk.width / 1000) ** 2 + (sk.depth / 1000) ** 2) / 12
    f.mass("spk", sk.mass_kg, (Ixy, Ixy, Iz))
    f.mass("ps", 1.6)                                     # seat flange, plate, collar
    # ---------------- rotating hub
    f.node("hl", (0, 0, zl)); f.node("hu", (0, 0, zu))
    kb = j.bearing_radial
    f.spring("hl", "pl", (kb, kb, 5 * kb, 0, 0, 0))      # lower: radial + axial (weight)
    f.spring("hu", "pu", (kb, kb, 0, 0, 0, 0))           # upper floats axially
    kphi = j.phi_belt_ea / _phi_span(d) * 2 * (d.rim_pitch_dia / 2) ** 2
    f.spring("hl", None, (0, 0, 0, 0, 0, kphi))
    zd = d.disc_bottom + d.phi.disc_t / 2
    f.node("disc", (0, 0, zd)); f.rigid("hl", "disc")
    f.mass("disc", 1.54 + 0.5, (0.04, 0.04, 0.035))
    sply = (120 * 18 * j.disc_scale, 120 * 18 ** 3 / 12 * j.disc_scale, 18 * 120 ** 3 / 12 * j.disc_scale,
            120 * 18 ** 3 / 3 * j.disc_scale)
    zt = h.upper_plate_bottom + h.upper_plate_t / 2
    f.node("upl", (0, 0, zt)); f.rigid("hu", "upl")
    f.mass("upl", 0.9)
    for sx in (-1, 1):
        for sy in (-1, 1):
            nm = f"post{sx:+d}{sy:+d}"
            f.node(nm + "b", (sx * h.post_xy, sy * h.post_xy, d.disc_top + a.root_plate_t / 2))
            f.node(nm + "t", (sx * h.post_xy, sy * h.post_xy, zt))
            f.beam("disc", nm + "b", E_PLY, G_PLY, sply, RHO_PLY, ref=(0, 0, 1))
            f.beam(nm + "b", nm + "t", E_AL, G_AL, SEC["2020"], RHO_AL, ref=(1, 0, 0), nseg=3)
            f.rigid("upl", nm + "t")
    # ---------------- arm (40x80 flat), root on the disc
    zar = d.arm_bottom + a.height / 2
    arm_sec = SEC["4080s8"]          # ref z up: Iy (about local y = horizontal) = weak axis
    xs = sorted({a.r_inner, a.r_inner + 27.5, a.r_inner + 62.5, a.r_inner + 97.5,
                 R - r.mast_offset - r.block_pitch / 2, R - r.mast_offset + r.block_pitch / 2,
                 a.r_outer - 20, a.r_outer})
    prev = None
    for k, x in enumerate(xs):
        f.node(f"a{k}", (x, 0, zar))
        if prev is not None:
            f.beam(prev, f"a{k}", E_AL, G_AL, (arm_sec[0], arm_sec[1], arm_sec[2], arm_sec[3]), RHO_AL,
                   ref=(0, 0, 1), nseg=max(1, int((x - xs[k - 1]) / 80)))
        prev = f"a{k}"
    ia = {x: f"a{k}" for k, x in enumerate(xs)}
    # aluminium root plate (10 thick) ties the arm root rows and the post feet together, ply disc underneath
    tr, wr = a.root_plate_t, a.root_w
    sroot = (tr * wr, wr * tr ** 3 / 12, tr * wr ** 3 / 12, wr * tr ** 3 / 3)
    zr = d.disc_top + a.root_plate_t / 2
    f.node("root", (0, 0, zr)); f.rigid("disc", "root")
    for x in (a.r_inner + 27.5, a.r_inner + 62.5, a.r_inner + 97.5):   # arm bolt rows
        f.node(f"dr{x:.0f}", (x, 0, zr))
        f.beam("root", f"dr{x:.0f}", E_AL, G_AL, sroot, RHO_AL, ref=(0, 0, 1))
        f.beam("disc", f"dr{x:.0f}", E_PLY, G_PLY, sply, RHO_PLY, ref=(0, 0, 1))
        f.rigid(f"dr{x:.0f}", ia[x])
    for sx in (-1, 1):
        for sy in (-1, 1):
            f.beam("root", f"post{sx:+d}{sy:+d}b", E_AL, G_AL, sroot, RHO_AL, ref=(0, 0, 1))
    # ---------------- tip outrigger and stays
    tip = ia[a.r_outer - 20]
    zo = d.arm_bottom - 10
    f.node("out0", (a.r_outer - 20, 0, zo)); f.rigid(tip, "out0")
    for sy in (-1, 1):
        f.node(f"out{sy}", (a.r_outer - 20, sy * h.stay_tip_y, zo))
        f.beam("out0", f"out{sy}", E_AL, G_AL, SEC["2020"], RHO_AL, ref=(0, 0, 1), nseg=2)
        f.node(f"anc{sy}", d.stay_points(sy)[0])
        f.rigid("upl", f"anc{sy}")
        L = np.linalg.norm(f.xyz[f.n(f"out{sy}")] - f.xyz[f.n(f"anc{sy}")])
        ea = L / (L / j.rope_ea + 1 / j.stay_anchor)
        f.trusses.append((f.n(f"anc{sy}"), f.n(f"out{sy}"), ea))
    f.mass("out0", 0.25)
    # ---------------- R carriage on 2 rail blocks, R belt spring along the arm
    xp = R - r.mast_offset
    zcar = d.rplate_bottom + r.plate_t / 2
    f.node("car", (xp, 0, zcar))
    f.mass("car", 1.5, (0.006, 0.008, 0.008))
    for sx in (-1, 1):
        xa = xp + sx * r.block_pitch / 2
        an = ia[xa]
        b_arm, b_car = f"ba{sx}", f"bc{sx}"
        f.node(b_arm, (xa, r.rail_y, d.arm_top + 14)); f.rigid(an, b_arm)
        f.node(b_car, (xa, r.rail_y, d.arm_top + 14)); f.rigid("car", b_car)
        f.spring(b_car, b_arm, (0, j.block, j.block, j.block_roll, j.block_roll, j.block_roll))
    x_in, x_out = r.rail_x0 - 35.0, a.r_outer - 20
    kR = j.r_belt_ea / max(R - x_in, 50) + j.r_belt_ea / max(x_out - R, 50)
    an_mid = ia[xp - r.block_pitch / 2]
    f.spring("car", an_mid, (kR, 0, 0, 0, 0, 0))
    # ---------------- mast 4040 with braces, Z carriage, boom
    mb = d.mast_bottom
    f.node("m0", (R, 0, mb)); f.rigid("car", "m0")
    bt = mb + z.brace_top
    f.node("mb", (R, 0, bt))
    f.node("mz", (R, 0, Zb))
    f.node("mt", (R, 0, d.mast_top))
    s40 = SEC["4040s8"]
    lin = 0.6   # extra kg/m on the mast: lead screw, drag chain, cables
    rho_m = RHO_AL + lin / 1000 / s40[0] / 1000
    zs_ = sorted([bt, Zb, d.mast_top])
    f.beam("m0", "mb", E_AL, G_AL, s40, rho_m, ref=(1, 0, 0), nseg=2)
    if Zb > bt:
        f.beam("mb", "mz", E_AL, G_AL, s40, rho_m, ref=(1, 0, 0), nseg=max(1, int((Zb - bt) / 120)))
        f.beam("mz", "mt", E_AL, G_AL, s40, rho_m, ref=(1, 0, 0), nseg=max(1, int((d.mast_top - Zb) / 120)))
    for k, (x, y) in enumerate(BRACES(d, R)):
        nm = f"bf{k}"
        f.node(nm, (x, y, d.rplate_top))
        f.rigid("car", nm)
        f.beam(nm, "mb", E_AL, G_AL, SEC["2020"], RHO_AL, ref=(0, 0, 1), nseg=2)
    f.mass("m0", 0.45)                                   # Z motor, mount, brackets
    f.mass("mt", 0.15)
    f.mass("mz", 0.65 + 0.19, (0.0008, 0.0008, 0.0008))  # Z carriage, plates, blocks, laser, camera and its bracket
    bm = d.boom
    x0 = R - (z.mast_d / 2 + z.plate_gap + z.plate_t) - bm.socket_len
    f.node("bm0", (x0, 0, Zb)); f.rigid("mz", "bm0")
    f.node("bm1", (x0 - bm.tube_len, 0, Zb))
    f.beam("bm0", "bm1", 100000.0, 4000.0, tube(bm.tube_od, bm.tube_id), 1.6e-9, ref=(0, 0, 1), nseg=3)
    f.node("mic", (R - d.boom_reach, 0, Zb)); f.rigid("bm1", "mic")
    f.mass("bm1", 0.04)                                  # holder
    f.mass("mic", 0.12)                                  # mic body
    return f


def _phi_span(d: Design):
    C = d.phi_motor_centre_dist
    return math.sqrt(C ** 2 - (d.rim_pitch_dia / 2 - d.pulley_pitch_dia / 2) ** 2)


def analyse(f: Frame, nmodes=6):
    K, M, free = f.assemble()
    Kf, Mf = K[np.ix_(free, free)], M[np.ix_(free, free)]
    # Guyan condensation of the massless dofs (exact for them), then a
    # symmetric eigenproblem on the lumped (diagonal) mass
    md = np.diag(Mf)
    rot = (free % 6) >= 3
    mas = np.where(md > np.where(rot, 1e-6, 1e-8))[0]
    sla = np.setdiff1d(np.arange(len(free)), mas)
    Kss = Kf[np.ix_(sla, sla)]
    X = np.linalg.solve(Kss, Kf[np.ix_(sla, mas)])
    Kr = Kf[np.ix_(mas, mas)] - Kf[np.ix_(mas, sla)] @ X
    Kr = (Kr + Kr.T) / 2
    Dm = 1 / np.sqrt(md[mas])
    w2, Y = eigh(Dm[:, None] * Kr * Dm[None, :], subset_by_index=[0, nmodes - 1])
    Vm = Dm[:, None] * Y
    V = np.zeros((len(free), nmodes))
    V[mas] = Vm
    V[sla] = -X @ Vm
    freqs = np.sqrt(np.maximum(w2, 0)) / (2 * math.pi)
    full = np.zeros((K.shape[0], nmodes))
    full[free, :] = V
    mic = f.n("mic")
    modes = []
    for k in range(nmodes):
        u = full[6 * mic:6 * mic + 3, k]
        n = np.linalg.norm(u)
        dirn = np.abs(u) / (n if n > 0 else 1)
        name = ["radial", "sideways", "vertical"][int(np.argmax(dirn))]
        # where the strain energy sits: speaker/post vs arm
        spk = full[6 * f.n("spk"):6 * f.n("spk") + 3, k]
        modes.append((freqs[k], name, dirn, np.linalg.norm(spk) / (n if n > 0 else 1)))
    # mic tip static stiffness
    stiff = []
    Kinv_cols = []
    for dof in range(3):
        F = np.zeros(K.shape[0]); F[6 * mic + dof] = 1.0
        u = np.zeros(K.shape[0])
        u[free] = np.linalg.solve(Kf, F[free])
        stiff.append(1.0 / u[6 * mic + dof])
    return modes, stiff


def settle_s(f_hz, zeta=0.02, ratio=20.0):
    """Seconds for a free vibration to fall by `ratio` (1 mm to 0.05 mm)."""
    return math.log(ratio) / (zeta * 2 * math.pi * f_hz)


def report(d: Design):
    lines = ["## Frame model: sway, bounce and settle time", "",
             "3D beam model of the whole machine (`scanner_cad/fem.py`): base cross on its feet, steel post on "
             "the drive-plate standoffs, both hub bearings as springs, plywood disc and aluminium root plate, 40x80 arm, "
             "tension stays, R carriage on two rail blocks, R and PHI belts as springs, 40x40 mast on four corner brackets, Z carriage, "
             "boom and mic, and the 100 lb speaker on the seat. Joint stiffnesses are estimates, so each pose is "
             "solved three times: soft joints (half), nominal, stiff joints (double).", ""]
    lines += ["| Pose (R, Z) | Mode 1 | Mode 2 | Mode 3 | Mode 4 | Mic tip stiffness radial / sideways / vertical (N/mm) |",
              "|---|---|---|---|---|---|"]
    worst = None
    for R, Zb in ((d.r.r_min, d.z.boom_min), (700, 1290), (d.r.r_max, d.z.boom_max), (d.r.r_max, d.z.boom_min)):
        cells = []
        for scale in (0.5, 1.0, 2.0):
            j = Joints()
            j.bearing_radial *= scale; j.disc_scale *= scale; j.block *= scale; j.block_roll *= scale; j.stay_anchor *= scale
            modes, stiff = analyse(build_frame(d, R, Zb, j), 4)
            cells.append((modes, stiff))
        nom = cells[1]
        row = [f"{R:.0f}, {Zb:.0f}"]
        for k in range(4):
            lo, mid, hi = cells[0][0][k][0], nom[0][k][0], cells[2][0][k][0]
            row.append(f"{mid:.1f} Hz {nom[0][k][1]} ({lo:.1f} to {hi:.1f})")
        row.append(" / ".join(f"{s:.1f}" for s in nom[1]))
        lines.append("| " + " | ".join(row) + " |")
        m1 = cells[0][0][0][0]
        if worst is None or m1 < worst[0]:
            worst = (m1, R, Zb)
    f1 = worst[0]
    lines += ["", f"Lowest mode anywhere (soft joints): {f1:.1f} Hz at R {worst[1]:.0f}, Z {worst[2]:.0f}. "
              f"With 2 % damping (bolted aluminium) a 1 mm swing decays to 0.25 mm, the level at which "
              f"SpinScan starts recording, in {settle_s(f1, 0.02, 4.0):.1f} s (to 0.05 mm: {settle_s(f1, 0.02):.1f} s); "
              f"at 4 % damping {settle_s(f1, 0.04, 4.0):.1f} s. 0.25 mm of sway is 0.3 degrees of phase at 1 kHz and 5 degrees at 20 kHz, "
              "against a +/-1 mm position target. The sway sensor on the mic holder replaces the fixed wait: most scan moves are "
              "small and start below that level, so the wait is usually well under this worst case. "
              "Direction words are the mic tip's motion: radial = along the boom, sideways = along the scan circle.", ""]
    return "\n".join(lines)
