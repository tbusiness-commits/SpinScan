"""Screw-path check on the real 3D model.

Every printed part declares its screws in its own frame (printed.py,
``screws_*`` functions); assembly.py attaches them to the placed part, so
the screw moves with the part exactly as the part does. For each screw this
module walks along its axis through the assembled machine and checks:

- the shank passes only through clearance holes, slots and nut traps (no
  part material inside the shank, except the thread it is meant to bite);
- the head has room (no part inside the head) and sits on material;
- the end holds: enough thread in a tapped or printed hole, past the slot lip
  and through the T-nut, or fully through the nut, without bottoming in a
  blind hole or hitting the slot floor or anything beyond.

It also works out the range of lengths that would fit, so a wrong length
comes with the right one. Results go into CHECKS.md and FASTENERS.md.
"""
import math
from dataclasses import dataclass

from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN
from OCP.gp import gp_Pnt

DIA = {"M2": 2.0, "M2.5": 2.5, "M3": 3.0, "M4": 4.0, "M5": 5.0, "M6": 6.0, "M8": 8.0, "M10": 10.0}
HEAD = {"SHCS": {2: 3.8, 2.5: 4.5, 3: 5.5, 4: 7.0, 5: 8.5, 6: 10.0, 8: 13.0},
        "BHCS": {3: 5.7, 4: 7.6, 5: 9.5, 6: 10.5, 8: 14.0}}
STD = [4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 30, 35, 40, 45, 50, 55, 60, 70, 80, 90, 100]
TEE_BARREL = 8.0          # M4 tee nut barrel length


@dataclass
class Screw:
    group: str
    label: str            # the joint, for FASTENERS.md
    size: str             # "M3"
    length: float
    head: str             # SHCS, BHCS, FHCS
    p: tuple              # under-head point (part frame)
    dir: tuple            # into the work (part frame)
    end: str              # tap | form | tnut | nut | nyloc | teenut
    into: str = ""        # placed-part name (or prefix) that holds the thread
    extras: str = ""      # washers, nuts, T-nuts for the shopping list
    note: str = ""

    @property
    def d(self):
        return DIA[self.size]

    def name(self):
        return f"{self.size} x {self.length:g} {self.head}"


def world(screw: Screw, loc):
    """Screw in machine coordinates (returns (point, unit dir))."""
    t = loc.wrapped.Transformation()
    p = gp_Pnt(*screw.p).Transformed(t)
    q = gp_Pnt(*(screw.p[i] + screw.dir[i] for i in range(3))).Transformed(t)
    v = (q.X() - p.X(), q.Y() - p.Y(), q.Z() - p.Z())
    n = math.sqrt(sum(c * c for c in v))
    return (p.X(), p.Y(), p.Z()), tuple(c / n for c in v)


class Scene:
    """Point-in-solid queries against the placed parts, with box culling."""

    def __init__(self, model, skip=()):
        self.items = []
        for pl in model.parts:
            if pl.kind == "reference" or pl.name.startswith(tuple(skip)):
                continue
            shp = pl.world()
            for so in shp.Solids():
                bb = so.BoundingBox()
                self.items.append((pl.name, so.wrapped, (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)))

    def near(self, pts, pad):
        xs, ys, zs = zip(*pts)
        lo = (min(xs) - pad, min(ys) - pad, min(zs) - pad)
        hi = (max(xs) + pad, max(ys) + pad, max(zs) + pad)
        return [it for it in self.items
                if not (it[2][0] > hi[0] or it[2][1] < lo[0] or it[2][2] > hi[1] or it[2][3] < lo[1]
                        or it[2][4] > hi[2] or it[2][5] < lo[2])]

    @staticmethod
    def hits(cands, pt):
        out = set()
        x, y, z = pt
        for name, so, b in cands:
            if b[0] - 1e-6 <= x <= b[1] + 1e-6 and b[2] - 1e-6 <= y <= b[3] + 1e-6 and b[4] - 1e-6 <= z <= b[5] + 1e-6:
                c = BRepClass3d_SolidClassifier(so, gp_Pnt(x, y, z), 1e-4)
                if c.State() == TopAbs_IN:
                    out.add(name)
        return out


def _frame(u):
    a = (0, 0, 1.0) if abs(u[2]) < 0.9 else (1.0, 0, 0)
    v = (u[1] * a[2] - u[2] * a[1], u[2] * a[0] - u[0] * a[2], u[0] * a[1] - u[1] * a[0])
    n = math.sqrt(sum(c * c for c in v))
    v = tuple(c / n for c in v)
    w = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    return v, w


def _ring(p, u, v, w, s, r, n=8):
    if r == 0:
        return [tuple(p[i] + u[i] * s for i in range(3))]
    pts = []
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        ca, sa = math.cos(a) * r, math.sin(a) * r
        pts.append(tuple(p[i] + u[i] * s + v[i] * ca + w[i] * sa for i in range(3)))
    return pts


def _std_between(lo, hi):
    return [L for L in STD if lo - 1e-6 <= L <= hi + 1e-6]


def check_one(scene, sc: Screw, owner, p, u):
    d = sc.d
    v, w = _frame(u)
    reach = sc.length + 25.0
    hd = HEAD.get(sc.head, {}).get(d if d != int(d) else int(d), 1.8 * d)
    cands = scene.near([p, tuple(p[i] + u[i] * reach for i in range(3))], hd)
    into = lambda nm: bool(sc.into) and (nm == sc.into or nm.startswith(sc.into))
    ok_hit = lambda nm: into(nm) and sc.end in ("tap", "form")
    rs, rn, rf = 0.5 * d - 0.2, 0.5 * d + 1.0, 6.0 if d >= 4 else 4.5
    issues = []
    step = 0.5
    ss = [step / 2 + k * step for k in range(int(reach / step))]
    shank_hit, axis_hit, nut_hit, face_hit, eng = {}, {}, {}, {}, []
    for s in ss:
        a = scene.hits(cands, _ring(p, u, v, w, s, 0)[0])
        sh = set()
        for q in _ring(p, u, v, w, s, rs):
            sh |= scene.hits(cands, q)
        axis_hit[s], shank_hit[s] = a, sh
        if sc.end in ("tap", "form"):
            tc = [c for c in cands if into(c[0])]
            if any(scene.hits(tc, q) for q in _ring(p, u, v, w, s, 0.49 * d)):
                eng.append(s)
        if sc.end in ("nut", "nyloc", "teenut"):
            nh = set()
            for q in _ring(p, u, v, w, s, rn):
                nh |= scene.hits(cands, q)
            nut_hit[s] = nh
        if sc.end == "tnut":
            fh = set()
            for q in _ring(p, u, v, w, s, rf, 4):
                fh |= scene.hits(cands, q)
            face_hit[s] = fh
    # longest length before the shank meets something it should not
    lmax, blocker = None, ""
    for s in ss:
        bad = {n for n in shank_hit[s] if not ok_hit(n)} | axis_hit[s]
        if bad:
            lmax = s - step / 2
            blocker = sorted(bad)[0]
            break
    # shortest length that holds
    lmin, why = None, ""
    if sc.end in ("tap", "form"):
        need = (0.8 if sc.end == "tap" else 1.5) * d
        if eng:
            lmin = eng[0] - step / 2 + need
            if lmax is not None and lmax - (eng[0] - step / 2) < need - 0.01:
                issues.append(f"only {lmax - eng[0] + step / 2:.1f} mm of thread available in {sc.into}, needs {need:.1f}")
        else:
            issues.append(f"never reaches {sc.into}")
    elif sc.end == "tnut":
        fs = [s for s in ss if any(into(n) for n in face_hit[s])]
        if not fs:
            issues.append(f"does not reach a slot in {sc.into}")
        else:
            k = ss.index(fs[0])
            while k + 1 < len(ss) and any(into(n) for n in face_hit[ss[k + 1]]):
                k += 1
            lip_end = ss[k] + step / 2
            lmin = lip_end + 0.8 * d + 0.5
            why = f"slot lip ends {lip_end:.1f} under the head"
    elif sc.end in ("nut", "nyloc"):
        lim = lmax if lmax is not None else reach
        solid = [s for s in ss if s < lim and nut_hit[s]]
        if solid:
            seat = solid[-1] + step / 2
            lmin = seat + (1.2 * d + 1.0 if sc.end == "nyloc" else 0.8 * d)
            why = f"nut seats {seat:.1f} under the head"
        else:
            issues.append("nothing clamped")
    elif sc.end == "teenut":
        solid = [s for s in ss if any(into(n) for n in nut_hit[s])]
        if solid:
            seat = solid[-1] + step / 2
            lmin = seat - TEE_BARREL + 0.8 * d
            lmax = seat if lmax is None else min(lmax, seat)
            blocker = "tee nut flange face"
            why = f"tee nut flange {seat:.1f} under the head"
    if lmin is not None and sc.length < lmin - 0.01:
        issues.append(f"too short: needs at least {lmin:.1f}" + (f" ({why})" if why else ""))
    if lmax is not None and sc.length > lmax + 0.01:
        issues.append(f"too long: hits {blocker} beyond {lmax:.1f}")
    # head room and seat
    if sc.head != "FHCS":
        rh = hd / 2
        room = set()
        for s in (-0.3, -0.5 * d):
            for r in (0.5 * rh, 0.95 * rh):
                for q in _ring(p, u, v, w, s, r):
                    room |= scene.hits(cands, q)
        if room:
            issues.append("head buried in " + ", ".join(sorted(room)))
        seat = sum(1 for q in _ring(p, u, v, w, 0.3, 0.8 * rh) if scene.hits(cands, q))
        if seat < 5:
            issues.append("head not seated on material")
    fits = _std_between(lmin if lmin is not None else 0, lmax if lmax is not None else 200)
    return dict(screw=sc, owner=owner, issues=issues, lmin=lmin, lmax=lmax, fits=fits)


def run(model, log=print):
    scene = Scene(model, skip=("z_cable_chain_envelope", "electronics_enclosure", "phi_tension_screw"))
    res = []
    for pl in model.parts:
        for sc in (pl.screws or []):
            p, u = world(sc, pl.loc)
            r = check_one(scene, sc, pl.name, p, u)
            res.append(r)
            if r["issues"]:
                log(f"  screw {pl.name}: {sc.label}: {sc.name()}: " + "; ".join(r["issues"]))
    return res


def report(res):
    bad = [r for r in res if r["issues"]]
    L = ["## Screw paths through the printed parts\n",
         f"Every screw that holds a printed part was traced through the assembled model ({len(res)} screws): "
         "clearance holes line up, heads have room and sit on material, and each screw ends in enough thread, "
         "past the slot lip and through the T-nut, or fully through its nut, without bottoming or hitting anything. "
         + ("All pass.\n" if not bad else f"**{len(bad)} fail** (listed first).\n"),
         "| Part | Joint | Screw | Ends in | Fits (mm) | Result |", "|---|---|---|---|---|---|"]
    seen = set()
    for r in sorted(res, key=lambda r: (not r["issues"], r["owner"])):
        sc = r["screw"]
        key = (r["owner"].rstrip("0123456789_+-"), sc.label, sc.name(), tuple(r["issues"]))
        if key in seen:
            continue
        seen.add(key)
        rng = f"{r['lmin']:.1f} to {r['lmax']:.1f}" if r["lmin"] is not None and r["lmax"] is not None else \
            (f"{r['lmin']:.1f} or longer" if r["lmin"] is not None else "")
        end = {"tap": f"tapped {sc.into}", "form": f"printed hole ({sc.into})", "tnut": f"T-nut in {sc.into}",
               "nut": "nut", "nyloc": "nyloc nut", "teenut": "tee nut"}[sc.end]
        L.append(f"| {r['owner']} | {sc.label} | {sc.name()} | {end} | {rng} | "
                 + ("OK" if not r["issues"] else "**" + "; ".join(r["issues"]) + "**") + " |")
    return "\n".join(L) + "\n", len(bad)
