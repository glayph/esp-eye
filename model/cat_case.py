"""Cat mini-pad case (mm). X = width, Y = depth (front is -Y), Z = up.
v2: front ears re-sculpted (chubby rounded ears). Needs: numpy trimesh manifold3d scikit-image scipy rtree"""
import numpy as np, trimesh, manifold3d as m3

# ---- parameters ----
W, D, H = 80.0, 68.0, 72.0      # body size (without ears / feet)
T = 2.4                          # wall thickness
SPLIT = -2.0                     # front / back seam position (Y)
SCR_W, SCR_H, SCR_Z = 52.0, 40.0, 0.0   # screen window
GAP = 0.25                       # fit clearance
N_FRONT, N_SIDE = 3.5, 4.0       # roundness (2 = ellipsoid, higher = boxier)

def mesh_m(v, f):
    return m3.Manifold(m3.Mesh(np.array(v, np.float32), np.array(f, np.uint32)))

# ======================= chubby ear sculptor (implicit SDF -> marching cubes) =======================
from skimage.measure import marching_cubes

def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25
def smax(a, b, k): return -smin(-a, -b, k)

def sd_body(X, Y, Z, h):
    """pseudo-SDF of the outer superellipsoid body (negative inside)."""
    a, b, c = W/2, D/2, H/2
    def F(x, y, z):
        Xn, Yn, Zn = np.abs(x)/a, np.abs(y)/b, np.abs(z)/c
        return (Xn**N_FRONT + Zn**N_FRONT)**(N_SIDE/N_FRONT) + Yn**N_SIDE
    f = F(X, Y, Z)
    gx, gy, gz = np.gradient(f, h, h, h)
    return (f - 1.0) / np.maximum(np.sqrt(gx*gx + gy*gy + gz*gz), 1e-6)

def sd_tri2d(px, pz, v):
    """exact 2D signed distance to a triangle (v: 3x2)."""
    e = [v[1]-v[0], v[2]-v[1], v[0]-v[2]]
    d = np.full(px.shape, np.inf, np.float32); s = np.ones(px.shape, np.float32)
    for i in range(3):
        a = v[i]; ee = e[i]
        wx, wz = px - a[0], pz - a[1]
        t = np.clip((wx*ee[0] + wz*ee[1]) / (ee @ ee), 0, 1)
        bx, bz = wx - ee[0]*t, wz - ee[1]*t
        d = np.minimum(d, bx*bx + bz*bz)
    # winding sign
    def cross(a, b): return a[0]*b[1] - a[1]*b[0]
    sgn = np.sign(cross(e[0], -e[2]))
    c0 = (px-v[0][0])*e[0][1] - (pz-v[0][1])*e[0][0]
    c1 = (px-v[1][0])*e[1][1] - (pz-v[1][1])*e[1][0]
    c2 = (px-v[2][0])*e[2][1] - (pz-v[2][1])*e[2][0]
    inside = ((np.sign(c0) == -sgn) & (np.sign(c1) == -sgn) & (np.sign(c2) == -sgn))
    return np.sqrt(d) * np.where(inside, -1.0, 1.0)

def make_ear(P, h=0.2, shell=None):
    # --- grid (local box around the +X ear) ---
    x0, x1, y0, y1, z0, z1 = P["box"]
    xs = np.arange(x0, x1, h, dtype=np.float32); ys = np.arange(y0, y1, h, dtype=np.float32); zs = np.arange(z0, z1, h, dtype=np.float32)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")

    # --- chubby ear: hull of 3 spheres  =  union of spheres along the weighted triangle ---
    C = np.array(P["centers"], np.float32); R = np.array(P["radii"], np.float32)
    n = P["samples"]; ear = np.full(X.shape, 1e9, np.float32)
    for i in range(n+1):
        for j in range(n+1-i):
            l = np.array([i/n, j/n, (n-i-j)/n], np.float32)
            p = l @ C; r = l @ R
            ear = np.minimum(ear, np.sqrt((X-p[0])**2 + (Y-p[1])**2 + (Z-p[2])**2) - r)

    # --- pocket: rounded-triangle prism  ∩  big spherical dish (soft bowl) ---
    cen = C[:, [0, 2]]; g = cen.mean(0)
    pv = g + P["pocket_scale"] * (cen - g)
    tri = sd_tri2d(X, Z, pv.astype(np.float32)) - P["pocket_round"]
    yc = P["pocket_face_y"] + P["pocket_depth"] - P["dish_R"]
    dish = np.sqrt((X-g[0]-P["pocket_dx"])**2 + (Y-yc)**2 + (Z-g[1]-P["pocket_dz"])**2) - P["dish_R"]
    pocket = smax(tri, dish, 0.8)
    ear_f = smax(ear, -pocket, P["pocket_soft"])

    # --- fillet into the shell (body shrunk 0.15 so its surface stays hidden under the real shell) ---
    # body term: pseudo-SDF far away, EXACT distance to the real (faceted) shell mesh near the junction,
    # so the hidden skin can sit just 0.08 mm under the real surface -> no steps or creases
    body = sd_body(X, Y, Z, h)
    if shell is not None:
        from scipy.spatial import cKDTree
        tri = shell.triangles
        ctr = tri.mean(1)
        sel = ((ctr[:, 0] > x0-9) & (ctr[:, 0] < x1+9) & (ctr[:, 1] > y0-9) & (ctr[:, 1] < y1+9)
               & (ctr[:, 2] > z0-9) & (ctr[:, 2] < z1+9))
        sub = trimesh.Trimesh(shell.vertices, shell.faces[sel], process=False)
        pts_s, _ = trimesh.sample.sample_surface(sub, int(sub.area / 0.08**2))
        tree = cKDTree(pts_s)
        near = np.abs(body) < 5.0
        q = np.c_[X[near], Y[near], Z[near]]
        dist, _ = tree.query(q, workers=-1)
        body[near] = np.where(body[near] < 0, -dist, dist).astype(np.float32)
    body = body + P["body_inset"]
    field = smin(body, ear_f, P["fillet_k"])
    field[[0, -1], :, :] = 1; field[:, [0, -1], :] = 1; field[:, :, [0, -1]] = 1
    v, f, _, _ = marching_cubes(field, 0.0, spacing=(h, h, h))
    v = v + np.array([x0, y0, z0])
    m = trimesh.Trimesh(v, f, process=True); m.fix_normals()
    return m

def mirror(m):
    v = m.vertices.copy(); v[:, 0] *= -1
    return trimesh.Trimesh(v, m.faces[:, ::-1], process=True)

PARAMS = dict(
    box=(2.5, 41, -26, -0.5, 13, 53),
    centers=[(15.0, -9.6, 33.0), (31.0, -9.6, 27.0), (30.5, -10.6, 42.0)],
    radii=[7.2, 7.4, 6.5],
    samples=30,
    pocket_scale=0.74, pocket_round=2.7, pocket_face_y=-16.6, pocket_depth=3.0, dish_R=16.0,
    pocket_dx=0.0, pocket_dz=0.0, pocket_soft=1.6,
    fillet_k=5.0, body_inset=0.15,
)

# =====================================================================================

def body(off, nu=180, nv=90):
    """Rounded body, grown (+) or shrunk (-) by off."""
    a, b, c = W/2+off, D/2+off, H/2+off
    p = lambda t, n: np.sign(t)*np.abs(t)**(2/n)
    pts = []
    for v in np.linspace(-np.pi/2, np.pi/2, nv+1)[1:-1]:
        for u in np.linspace(-np.pi, np.pi, nu, endpoint=False):
            r = p(np.cos(v), N_SIDE)
            pts.append((a*r*p(np.cos(u), N_FRONT), b*p(np.sin(v), N_SIDE), c*r*p(np.sin(u), N_FRONT)))
    pts += [(0, -b, 0), (0, b, 0)]
    return m3.Manifold.hull_points(np.array(pts))

def box(y0, y1): return m3.Manifold.cube((200, y1-y0, 200)).translate((-100, y0, -100))

def rrect(w, h, r, y0, y1, x=0.0, z=0.0):
    """Rounded rectangle prism running along Y."""
    pts = [(x+sx*(w/2-r)+r*np.cos(t), y, z+sz*(h/2-r)+r*np.sin(t))
           for sx in (-1, 1) for sz in (-1, 1) for y in (y0, y1)
           for t in np.linspace(0, 2*np.pi, 48, endpoint=False)]
    return m3.Manifold.hull_points(np.array(pts))

def blob(spheres):
    return m3.Manifold.batch_hull([m3.Manifold.sphere(r, 40).translate(c) for c, r in spheres])

outer, inner = body(0), body(-T)
shell = outer - inner

# ---- feet (flat bottom) ----
feet = m3.Manifold()
for x in (-20, 20):
    for y in (-17, 17):
        feet += m3.Manifold.cylinder(8, 5, 5, 48).translate((x, y, -H/2-1.5))
feet -= inner

# ================= FRONT =================
front = (shell + feet) ^ box(-100, SPLIT)

# raised trim ring around the screen (paint it lavender)
ring = rrect(SCR_W+6, SCR_H+6, 16, -60, SPLIT-10, z=SCR_Z) - rrect(SCR_W, SCR_H, 13, -61, SPLIT-9, z=SCR_Z)
front += (body(1.0) - body(-0.4)) ^ ring
front -= rrect(SCR_W, SCR_H, 13, -60, SPLIT-10, z=SCR_Z)

# ears: smooth chubby cat ears (rounded rim, soft bowl pocket, base fillet into the shell)
_g = outer.to_mesh()
_e = make_ear(PARAMS, shell=trimesh.Trimesh(_g.vert_properties[:, :3], _g.tri_verts))
for _m in (_e, mirror(_e)):
    front += (mesh_m(_m.vertices, _m.faces) - body(-0.5)) ^ box(-100, SPLIT)

# dimples for the snap bumps
def li(off): return (W/2-T-off, H/2-T-off)
ax, cz = li(GAP)
SNAPS = [(ax-0.45, 0), (-(ax-0.45), 0), (0, cz-0.45), (0, -(cz-0.45))]
for x, z in SNAPS:
    front -= m3.Manifold.sphere(1.15, 40).translate((x, SPLIT-2.5, z))

# ================= BACK =================
back = (shell + feet) ^ box(SPLIT, 100)
# alignment lip with snap bumps
back += (body(-T+0.1) - body(-T-1.6)) ^ box(SPLIT, SPLIT+3)
back += (body(-T-GAP) - body(-T-1.6)) ^ box(SPLIT-4, SPLIT+0.01)
for x, z in SNAPS:
    back += m3.Manifold.sphere(1.0, 40).translate((x, SPLIT-2.5, z))
# clear the front ears where they meet the seam
back -= front

# USB-C opening + plug recess
back -= rrect(9.6, 3.6, 1.7, 15, 60, z=-12)
back -= rrect(13, 7, 3, D/2-1.1, 60, z=-12)
# 7 mm push button (right side seen from behind) + recess
back -= rrect(7.2, 7.2, 3.59, 15, 60, x=-14, z=-12)
back -= rrect(10, 10, 4.99, D/2-0.9, 60, x=-14, z=-12)
# microphone pinhole
back -= rrect(1.6, 1.6, 0.79, 15, 60, x=14, z=-12)
# speaker grille
for row, z in enumerate((-18.5, -21, -23.5)):
    for x in np.arange(-13.5, 13.6, 3.0):
        x2 = x + (1.5 if row == 1 else 0)
        if abs(x2) <= 13.6:
            back -= rrect(1.6, 1.6, 0.79, 15, 60, x=x2, z=z)

def to_tm(m):
    g = m.to_mesh()
    return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts)

def biggest(m):
    parts = sorted(m.decompose(), key=lambda p: -p.volume())
    print("  pieces:", len(parts), "dropped volume:", round(sum(p.volume() for p in parts[1:]), 2))
    return parts[0]

parts = {}
for name, m in (("front", front), ("back", back)):
    print(name); parts[name] = t = to_tm(biggest(m))
    print("  watertight:", t.is_watertight, "size:", t.extents.round(1))
    t.export(f"/mnt/user-data/outputs/cat_case_{name}.stl")
print("overlap mm3:", round((front ^ back).volume(), 2))
