"""Shaded orthographic views with dimensions, drawn with matplotlib.

Used for the drawing sheets (PNG/SVG) and for quick visual checks.
"""
import math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

BG = "#14171a"
INK = "#d8dde2"
DIM = "#E67A00"
NOTE = "#049AE5"

VIEWS = {
    # name: (view direction pointing from the eye into the scene, up vector)
    "front": ((-1, 0, 0), (0, 0, 1)),     # looking at the speaker's front baffle (-X)
    "side": ((0, 1, 0), (0, 0, 1)),       # looking along +Y
    "top": ((0, 0, -1), (0, 1, 0)),
    "iso": ((-1, -0.9, -0.55), (0, 0, 1)),
}


def _basis(view):
    d, up = VIEWS[view] if isinstance(view, str) else view
    d = np.array(d, float); d /= np.linalg.norm(d)
    up = np.array(up, float)
    right = np.cross(d, up); right /= np.linalg.norm(right)
    up2 = np.cross(right, d)
    return d, right, up2


def _edges(shape, tol=1.0):
    """Polylines for every edge of a shape (for crisp outlines)."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GCPnts import GCPnts_QuasiUniformDeflection
    lines = []
    for e in shape.Edges():
        try:
            c = BRepAdaptor_Curve(e.wrapped)
            disc = GCPnts_QuasiUniformDeflection(c, tol)
            if not disc.IsDone() or disc.NbPoints() < 2:
                continue
            pts = [disc.Value(i + 1) for i in range(disc.NbPoints())]
            lines.append(np.array([[q.X(), q.Y(), q.Z()] for q in pts]))
        except Exception:
            pass
    return lines


def tessellate(model, groups=("fixed", "moving", "reference"), tol=1.0, skip=(), edges=True):
    out = []
    for p in model.parts:
        if p.group not in groups or any(s in p.name for s in skip):
            continue
        shp = p.world()
        verts, tris = shp.tessellate(tol, 0.5)
        V = np.array([v.toTuple() for v in verts])
        F = np.array(tris)
        E = _edges(shp, tol) if (edges and p.color[3] >= 1) else []
        if len(F):
            out.append((p, V, F, E))
    return out


def vtk_image(mesh, view, centre, half_h, px=(1600, 1000), edge_rgb=(0.05, 0.05, 0.06), bg=BG):
    """Orthographic shaded render. Returns (rgb array, extent) where extent
    is (left, right, bottom, top) in view-plane mm, ready for imshow."""
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
    d, right, up = _basis(view)
    ren = vtk.vtkRenderer()
    bgc = tuple(int(bg[i:i + 2], 16) / 255 for i in (1, 3, 5))
    ren.SetBackground(*bgc)
    for p, V, F, E in mesh:
        pts = vtk.vtkPoints(); pts.SetData(numpy_to_vtk(V.astype(np.float64), deep=1))
        cells = np.hstack([np.full((len(F), 1), 3), F]).astype(np.int64).ravel()
        ca = vtk.vtkCellArray(); ca.SetCells(len(F), numpy_to_vtkIdTypeArray(cells, deep=1))
        pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(ca)
        nf = vtk.vtkPolyDataNormals(); nf.SetInputData(pd); nf.SetFeatureAngle(40); nf.SplittingOn()
        mp = vtk.vtkPolyDataMapper(); mp.SetInputConnection(nf.GetOutputPort())
        mp.SetResolveCoincidentTopologyToPolygonOffset()
        ac = vtk.vtkActor(); ac.SetMapper(mp)
        r, g, b, a = p.color
        pr = ac.GetProperty(); pr.SetColor(r, g, b); pr.SetOpacity(a)
        pr.SetAmbient(0.25); pr.SetDiffuse(0.8); pr.SetSpecular(0.15)
        ren.AddActor(ac)
        if E:
            lp = vtk.vtkPoints(); la = vtk.vtkCellArray(); n0 = 0
            allp = np.vstack(E)
            lp.SetData(numpy_to_vtk(allp.astype(np.float64), deep=1))
            for ln in E:
                la.InsertNextCell(len(ln))
                for i in range(len(ln)):
                    la.InsertCellPoint(n0 + i)
                n0 += len(ln)
            lpd = vtk.vtkPolyData(); lpd.SetPoints(lp); lpd.SetLines(la)
            lm = vtk.vtkPolyDataMapper(); lm.SetInputData(lpd)
            la_ = vtk.vtkActor(); la_.SetMapper(lm)
            la_.GetProperty().SetColor(*edge_rgb); la_.GetProperty().SetLineWidth(1.0)
            ren.AddActor(la_)
    cam = ren.GetActiveCamera()
    cam.ParallelProjectionOn()
    c = np.array(centre, float)
    cam.SetFocalPoint(*c)
    cam.SetPosition(*(c - d * 20000))
    cam.SetViewUp(*up)
    cam.SetParallelScale(half_h)
    cam.SetClippingRange(1, 60000)
    lk = vtk.vtkLightKit(); lk.AddLightsToRenderer(ren)
    win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.AddRenderer(ren)
    win.SetSize(*px); win.SetMultiSamples(8)
    win.Render()
    f = vtk.vtkWindowToImageFilter(); f.SetInput(win); f.SetInputBufferTypeToRGB(); f.Update()
    img = f.GetOutput()
    w_, h_, _ = img.GetDimensions()
    arr = vtk_to_numpy(img.GetPointData().GetScalars()).reshape(h_, w_, 3)[::-1]
    cx, cy = float(c @ right), float(c @ up)
    half_w = half_h * px[0] / px[1]
    win.Finalize()
    return arr, (cx - half_w, cx + half_w, cy - half_h, cy + half_h)


def draw(ax, mesh, view, centre, half_h, px=(1600, 1000)):
    arr, ext = vtk_image(mesh, view, centre, half_h, px)
    ax.imshow(arr, extent=ext, interpolation="lanczos")
    ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3])
    ax.set_aspect("equal")
    return ext


def project(view, pt):
    d, right, up = _basis(view)
    pt = np.array(pt, float)
    return float(pt @ right), float(pt @ up)


def dim(ax, view, p0, p1, offset, text=None, color=DIM, fs=7):
    """Linear dimension between two 3D points, offset perpendicular in the
    view plane by `offset` (mm)."""
    a, b = np.array(project(view, p0)), np.array(project(view, p1))
    v = b - a
    if np.linalg.norm(v) < 1e-6:
        return
    n = np.array([-v[1], v[0]]) / np.linalg.norm(v)
    a2, b2 = a + n * offset, b + n * offset
    ax.plot([a[0], a2[0]], [a[1], a2[1]], color=color, lw=0.4)
    ax.plot([b[0], b2[0]], [b[1], b2[1]], color=color, lw=0.4)
    ax.annotate("", xy=b2, xytext=a2, arrowprops=dict(arrowstyle="<->", color=color, lw=0.6,
                                                     shrinkA=0, shrinkB=0))
    m = (a2 + b2) / 2
    ang = math.degrees(math.atan2(v[1], v[0]))
    if ang > 90: ang -= 180
    if ang < -90: ang += 180
    label = text if text is not None else f"{np.linalg.norm(b - a):.0f}"
    ax.text(m[0], m[1], label, color=color, fontsize=fs, ha="center", va="bottom",
            rotation=ang, rotation_mode="anchor",
            bbox=dict(fc=BG, ec="none", pad=0.6))


def label(ax, view, pt, text, dx=60, dy=60, color=NOTE, fs=7):
    x, y = project(view, pt)
    ax.annotate(text, xy=(x, y), xytext=(x + dx, y + dy), color=color, fontsize=fs,
                arrowprops=dict(arrowstyle="-", color=color, lw=0.5),
                bbox=dict(fc=BG, ec="none", pad=0.6))


def figure(w=16, h=10):
    fig = plt.figure(figsize=(w, h), facecolor=BG)
    return fig


def style(ax, title=None):
    ax.set_facecolor(BG)
    ax.axis("off")
    if title:
        ax.set_title(title, color=INK, fontsize=10, loc="left")
