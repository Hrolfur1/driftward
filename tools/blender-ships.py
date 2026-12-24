# Builds a 3D model of every Driftward hull in Blender and saves each as models/ships/<name>.glb.
#
#   node tools/ship-data.js
#   blender -b --factory-startup -P tools/blender-ships.py -- [name ...]
#   node tools/pack-ships.js
#
# Models are in ship units (the hull outline spans about -1..1.4 along x), x forward, z up, and y to the
# left (the game's y flipped). Each has three materials: "paint" (the game's own 2D painting of the ship is
# laid over it from above), "glass" (canopies) and "glow" (engine nozzles, hangar mouths). Ambient
# occlusion is baked into the "ao" colour attribute. Turrets are left off: the game adds them so they can aim.
# A model can be reshaped by hand in Blender and saved over its .glb, as long as the three materials stay.
import bpy, bmesh, json, math, os, random, sys
from mathutils import Vector, Matrix

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
OUT = os.path.join(ROOT, 'models', 'ships')
ONLY = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
HZ = 0.1          # half the hull's thickness
SPINE = 0.05      # how far the raised spine stands above the deck

def P(x, y, z=0.0): return Vector((x, -y, z))   # game coordinates to model coordinates

def inside(pt, poly):
    x, y = pt; c = False
    for i in range(len(poly)):
        x1, y1 = poly[i]; x2, y2 = poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: c = not c
    return c

class Builder:
    def __init__(self):
        self.bm = bmesh.new()
    def mat(self, faces, m):
        for f in faces: f.material_index = m
    def prism(self, pts, z0, z1, m=0, bevel=0.0, inset=None, smooth=False, segs=2):
        bm = self.bm
        if len(pts) < 3: return
        # outlines are listed either way round: make them counter-clockwise in model space
        area = sum(pts[i - 1][0] * -pts[i][1] - pts[i][0] * -pts[i - 1][1] for i in range(len(pts)))
        if area < 0: pts = pts[::-1]
        lo = [bm.verts.new(P(x, y, z0)) for x, y in pts]
        hi = [bm.verts.new(P(x, y, z1)) for x, y in pts]
        n = len(pts); faces = []
        top = bm.faces.new(hi); bot = bm.faces.new(lo[::-1]); faces += [top, bot]
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
        rim = list({e for f in faces for e in f.edges})
        if bevel > 0:
            res = bmesh.ops.bevel(bm, geom=rim, offset=bevel, segments=segs, profile=0.5, affect='EDGES', clamp_overlap=True)
            faces = list({f for f in faces if f.is_valid} | set(res['faces']))
            top = max((f for f in faces if f.is_valid), key=lambda f: (f.normal.z > 0.99) * f.calc_area())
        if inset:
            t, d = inset
            r = bmesh.ops.inset_region(bm, faces=[top], thickness=t, depth=0, use_even_offset=True)
            r2 = bmesh.ops.inset_region(bm, faces=[top], thickness=t * 0.6, depth=d, use_even_offset=True)
            faces += r['faces'] + r2['faces']
        for f in faces:
            if f.is_valid: f.material_index = m; f.smooth = smooth
    def tube(self, a, b, r0, r1=None, seg=10, m=0, caps=True, smooth=True):
        bm = self.bm; r1 = r0 if r1 is None else r1
        a, b = Vector(a), Vector(b); ax = (b - a)
        if ax.length < 1e-6: return
        q = ax.normalized().to_track_quat('Z', 'Y').to_matrix()
        ra = [bm.verts.new(a + q @ Vector((math.cos(t) * r0, math.sin(t) * r0, 0))) for t in [i / seg * math.tau for i in range(seg)]]
        rb = [bm.verts.new(b + q @ Vector((math.cos(t) * r1, math.sin(t) * r1, 0))) for t in [i / seg * math.tau for i in range(seg)]]
        fs = []
        for i in range(seg):
            j = (i + 1) % seg
            f = bm.faces.new((ra[i], ra[j], rb[j], rb[i])); f.smooth = smooth; fs.append(f)
        if caps:
            if r0 > 1e-5: fs.append(bm.faces.new(ra[::-1]))
            if r1 > 1e-5: fs.append(bm.faces.new(rb))
        self.mat(fs, m); return ra, rb
    def box(self, c, size, m=0, rot=0.0, bevel=0.0, segs=1):
        bm = self.bm
        r = bmesh.ops.create_cube(bm, size=1.0)
        vs = r['verts']
        M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Diagonal((*size, 1.0))
        bmesh.ops.transform(bm, matrix=M, verts=vs)
        fs = list({f for v in vs for f in v.link_faces})
        if bevel > 0:
            es = list({e for f in fs for e in f.edges})
            res = bmesh.ops.bevel(bm, geom=es, offset=bevel, segments=segs, profile=0.5, affect='EDGES', clamp_overlap=True)
            fs = [f for f in fs if f.is_valid] + res['faces']
        self.mat(fs, m); return fs
    def dome(self, c, rx, ry, rz, m, seg=12, rings=4):
        bm = self.bm; c = Vector(c); rows = []
        for k in range(rings + 1):
            ph = k / rings * math.pi / 2
            if k == rings: rows.append([bm.verts.new(c + Vector((0, 0, rz)))]); break
            rows.append([bm.verts.new(c + Vector((math.cos(t) * math.cos(ph) * rx, math.sin(t) * math.cos(ph) * ry, math.sin(ph) * rz)))
                         for t in [i / seg * math.tau for i in range(seg)]])
        fs = []
        for k in range(rings):
            A, Bv = rows[k], rows[k + 1]
            for i in range(seg):
                j = (i + 1) % seg
                f = bm.faces.new((A[i], A[j], Bv[j], Bv[i]) if len(Bv) > 1 else (A[i], A[j], Bv[0])); f.smooth = True; fs.append(f)
        fs.append(bm.faces.new(rows[0][::-1]))
        self.mat(fs, m)

def build(d):
    B = Builder(); hull = d['hull']
    hw = max(abs(y) for _, y in hull); L = max(x for x, _ in hull) - min(x for x, _ in hull)
    t = min(0.06, hw * 0.22)
    B.prism(hull, -HZ, HZ, bevel=min(0.035, hw * 0.12), inset=(t, SPINE))
    on_hull = lambda x, y: inside((x, y), hull) or any(inside((x, y), h) for h in d['hulls'])
    deck = lambda x, y: HZ if on_hull(x, y) else 0.02
    for h in d['hulls']:
        w = max(abs(h[i][1] - h[i - 1][1]) for i in range(len(h)))
        B.prism(h, -HZ * 0.8, HZ * 0.8, bevel=0.025, inset=(min(0.04, w * 0.15), SPINE * 0.7))
    for w in d['wings']: B.prism(w, -0.045, 0.0, bevel=0.012, segs=1)
    for w in d['fins']: B.prism(w, -0.035, 0.005, bevel=0.01, segs=1)
    # struts, lattice spine, container ring, sails
    for ax, ay, bx, by, sw in d['spars']:
        B.tube(P(ax, ay, 0), P(bx, by, 0), sw * 0.45, seg=8)
    if d['truss']:
        t0, t1, tw = d['truss']; n = max(3, round((t1 - t0) / (tw * 1.1))); st = (t1 - t0) / n; r = max(0.012, tw * 0.07)
        for yy in (-tw, tw):
            for zz in (-0.04, 0.04): B.tube(P(t0, yy, zz), P(t1, yy, zz), r, seg=6)
        for i in range(n):
            x0 = t0 + i * st
            for zz in (-0.04, 0.04):
                B.tube(P(x0, -tw, zz), P(x0 + st, tw, zz), r * 0.8, seg=5); B.tube(P(x0, tw, zz), P(x0 + st, -tw, zz), r * 0.8, seg=5)
            B.tube(P(x0 + st, -tw, 0.0), P(x0 + st, tw, 0.0), r * 0.8, seg=5)
    if d['ring']:
        rx, rr, rw, rn = d['ring']; rn = int(rn)
        for k in range(4):
            a = k / 4 * math.tau + math.pi / 4
            B.tube(P(rx, 0, 0), P(rx + math.cos(a) * rr, math.sin(a) * rr, 0), rw * 0.18, seg=6)
        for k in range(rn):
            a0, a1 = k / rn * math.tau + 0.06, (k + 1) / rn * math.tau - 0.06; am = (a0 + a1) / 2
            ln = 2 * rr * math.sin((a1 - a0) / 2)
            B.box(P(rx + math.cos(am) * rr, math.sin(am) * rr, 0), (rw * 0.95, ln, rw * 0.8), rot=-am)
    for sx, sy, sl, sw in d['sails']:
        sg = 1 if sy >= 0 else -1
        B.tube(P(sx, 0, 0), P(sx, sy + sg * sw / 2, 0), 0.015, seg=6)
        B.box(P(sx, sy, 0.0), (sl, sw, 0.008))
    # engines: a housing and a flared bell with a hot core
    for ex, ey, er in d['engines']:
        B.tube(P(ex + er * 0.9, ey, 0), P(ex - er * 0.15, ey, 0), er * 0.78, er * 0.92, seg=8)
        ra, rb = B.tube(P(ex - er * 0.15, ey, 0), P(ex - er * 0.6, ey, 0), er * 0.7, er * 0.9, seg=8, caps=False)
        B.tube(P(ex - er * 0.45, ey, 0), P(ex - er * 0.46, ey, 0), er * 0.68, er * 0.68, seg=8, m=2, caps=True)
    # cargo pods: ribbed rounded boxes
    for px, py, pl, pw, *_ in d['pods']:
        B.box(P(px, py, 0.0), (pl, pw * 0.94, pw * 0.74), bevel=min(pw, pl) * 0.14, segs=1)
        for k in range(1, 4):
            B.box(P(px - pl / 2 + pl * k / 4, py, 0.0), (pl * 0.04, pw, pw * 0.8))
    for rx, ry, rl, rw in d['radiators']:
        B.box(P(rx, ry, 0.0), (rl, rw, 0.014))
        for k in range(1, 6): B.box(P(rx, ry - rw / 2 + rw * k / 6, 0.012), (rl * 0.96, 0.008, 0.012))
    for dx, dy, dl, dw in d['drills']:
        ra, rb = B.tube(P(dx, dy, 0), P(dx + dl, dy, 0), dw / 2, 0.0, seg=10, smooth=False)
        for k in range(1, 4):
            fx = dx + dl * k / 4; r = dw / 2 * (1 - k / 4) * 1.06
            B.tube(P(fx - 0.006, dy, 0), P(fx + 0.006, dy, 0), r, seg=8, caps=False)
    if d['cutter']:
        kx, ky, kr = d['cutter']; bm = B.bm; n = 28
        for z0, z1 in ((-0.03, 0.03),):
            ring = []
            for k in range(n):
                a = k / n * math.tau; rr = (1.0 if k % 2 else 1.2) * kr
                ring.append((kx + math.cos(a) * rr, ky + math.sin(a) * rr))
            B.prism(ring, z0, z1, bevel=0.005)
    # parts on the deck
    for ax, ay, al, aw in d['armor']:
        z = deck(ax, ay)
        B.box(P(ax, ay, z + 0.012), (al, aw, 0.05), bevel=min(aw, 0.05) * 0.3, segs=1)
    for d0, d1, dw, dy, da in d['decks']:
        cx = (d0 + d1) / 2; z = deck(cx, dy)
        B.box(P(cx, dy, z + 0.004), (d1 - d0, dw * 2, 0.02), rot=-da)
    for hx, hy, hl, hw2 in d['hangars']:
        z = deck(hx, hy)
        B.box(P(hx, hy, z + 0.02), (hl * 0.9, hw2 * 0.5, 0.006), m=2)
    for gx, gy, gl in d['guns']:
        z = deck(gx, gy) + 0.03
        B.tube(P(gx, gy, z), P(gx + gl, gy, z), 0.028, seg=6)
        B.tube(P(gx + gl * 0.95, gy, z), P(gx + gl, gy, z), 0.036, seg=6)
        B.box(P(gx + gl * 0.17, gy, z), (gl * 0.35, 0.1, 0.07))
    if d['dish']:
        dx, dy, dr = d['dish']; z = deck(dx, dy)
        B.tube(P(dx, dy, z), P(dx, dy, z + 0.08), dr * 0.18, seg=8)
        bm = B.bm; seg = 16; rows = []
        for k in range(4):
            r = dr * k / 3; zz = z + 0.08 + 0.06 * (k / 3) ** 2
            rows.append([bm.verts.new(P(dx + math.cos(t) * r, dy + math.sin(t) * r, zz)) for t in [i / seg * math.tau for i in range(seg)]])
        for k in range(3):
            for i in range(seg):
                j = (i + 1) % seg
                try: f = bm.faces.new((rows[k][i], rows[k][j], rows[k + 1][j], rows[k + 1][i])); f.smooth = True
                except ValueError: pass
        B.tube(P(dx, dy, z + 0.08), P(dx, dy, z + 0.08 + dr * 0.9), 0.008, seg=5)
    for mx, my, ml, ma in d['masts']:
        z = deck(mx, my) + 0.01
        B.tube(P(mx, my, z), P(mx + math.cos(ma) * ml, my + math.sin(ma) * ml, z + 0.01), 0.01, seg=5)
    # greebles: small vents, hatches and boxes scattered over the deck, away from the bridge and the deck parts
    rnd = random.Random(d['name']); bx, by, bl, bw = d['bridge']
    xs = [x for x, _ in hull]; x0, x1 = min(xs), max(xs); taken = [(bx, by, bl / 2 + 0.05, bw / 2 + 0.05)]
    taken += [(a, b, l / 2, w / 2) for a, b, l, w in d['armor']] + [((a + b2) / 2, y, (b2 - a) / 2, w) for a, b2, w, y, _ in d['decks']]
    margin = lambda x, y, m: all(inside((x + ox, y + oy), hull) for ox, oy in ((m, 0), (-m, 0), (0, m), (0, -m)))
    n = int(3 + 5 * L * hw); placed = 0
    for _ in range(n * 6):
        if placed >= n: break
        x = rnd.uniform(x0, x1); y = rnd.uniform(-hw, hw) * 0.8
        l = rnd.uniform(0.08, 0.2); w = rnd.uniform(0.05, 0.1); h = rnd.uniform(0.015, 0.035)
        if not margin(x, y, max(l, w) * 0.7 + t) or any(abs(x - a) < l / 2 + c and abs(y - b) < w / 2 + e for a, b, c, e in taken): continue
        for my in ((1, -1) if abs(y) > 0.04 else (1,)):
            B.box(P(x, y * my, HZ + SPINE + h / 2 - 0.004), (l, w, h))
        taken.append((x, y, l / 2, w / 2)); taken.append((x, -y, l / 2, w / 2)); placed += 1
    # a row of ribs down each flank of a long hull
    if L > 1.6:
        for k in range(int(L / 0.18)):
            x = x0 + 0.12 + k * 0.18
            for my in (1, -1):
                ys = [y for y in [i / 40 * hw for i in range(41)] if inside((x, y * my), hull)]
                if not ys or max(ys) < 0.1: continue
                B.box(P(x, (max(ys) - 0.01) * my, 0.0), (0.035, 0.03, HZ * 1.5))

    zc = deck(bx, by) + (SPINE if inside((bx, by), hull) else 0)
    B.dome(P(bx, by, zc - 0.005), bl / 2, bw / 2, min(0.09, bw * 0.35), m=1)
    return B.bm

def material(name, col, emit=None, rough=0.5, metal=0.2):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 3.0
    return m

def main():
    data = json.load(open(os.path.join(ROOT, 'models', 'ships.json')))
    os.makedirs(OUT, exist_ok=True)
    sc = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.device = 'CPU'
    sc.world = sc.world or bpy.data.worlds.new('w')
    mats = [material('paint', (0.6, 0.62, 0.65)), material('glass', (0.06, 0.1, 0.16), rough=0.1, metal=0.6),
            material('glow', (1.0, 0.45, 0.18), emit=(1.0, 0.45, 0.18))]
    for d in data:
        if ONLY and d['name'] not in ONLY: continue
        bm = build(d)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        me = bpy.data.meshes.new(d['name']); bm.to_mesh(me); bm.free()
        for m in mats: me.materials.append(m)
        ob = bpy.data.objects.new(d['name'], me); sc.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        for o in sc.objects: o.select_set(o is ob)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40), keep_sharp_edges=True)
        ca = me.color_attributes.new('ao', 'BYTE_COLOR', 'CORNER'); me.color_attributes.active_color = ca
        sc.render.bake.target = 'VERTEX_COLORS'
        bpy.ops.object.bake(type='AO')
        path = os.path.join(OUT, d['name'] + '.glb')
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                                  export_vertex_color='ACTIVE', export_materials='EXPORT', export_apply=True)
        print('built', d['name'], len(me.vertices), 'verts', len(me.polygons), 'faces')
        bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)

main()
