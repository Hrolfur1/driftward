# Shared Blender helpers for tools/blender-ships.py and tools/blender-world.py: a mesh builder with
# the game's six materials, ambient-occlusion baking and .glb export.
import bpy, bmesh, math
from mathutils import Vector, Matrix

# material slots, in this order in every model (tools/pack-ships.js and the game rely on it)
MATS = ['paint', 'glass', 'glow', 'metal', 'window', 'solar']
PAINT, GLASS, GLOW, METAL, WINDOW, SOLAR = range(6)
LOOK = {'paint': ((0.62, 0.64, 0.67), None, 0.5, 0.2), 'glass': ((0.06, 0.1, 0.16), None, 0.1, 0.6),
        'glow': ((1.0, 0.45, 0.18), (1.0, 0.45, 0.18), 0.6, 0.0), 'metal': ((0.32, 0.33, 0.36), None, 0.4, 0.7),
        'window': ((1.0, 0.85, 0.6), (1.0, 0.85, 0.6), 0.5, 0.0), 'solar': ((0.08, 0.12, 0.22), None, 0.25, 0.6)}

def inside(pt, poly):
    x, y = pt; c = False
    for i in range(len(poly)):
        x1, y1 = poly[i]; x2, y2 = poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: c = not c
    return c

def ccw(pts):
    area = sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts)))
    return pts if area > 0 else pts[::-1]

class Builder:
    """Builds one mesh in model space (x forward, y left, z up)."""
    def __init__(self):
        self.bm = bmesh.new()
    def _mat(self, faces, m, smooth=None):
        for f in faces:
            if f.is_valid:
                f.material_index = m
                if smooth is not None: f.smooth = smooth
        return faces
    def prism(self, pts, z0, z1, m=PAINT, bevel=0.0, segs=2, insets=(), smooth=False, bottom_insets=()):
        """An outline (model-space x, y) extruded from z0 to z1, its rim bevelled, its top (and bottom) stepped by insets
        [(thickness, depth, material)]."""
        bm = self.bm
        if len(pts) < 3: return []
        pts = ccw(pts)
        lo = [bm.verts.new((x, y, z0)) for x, y in pts]
        hi = [bm.verts.new((x, y, z1)) for x, y in pts]
        n = len(pts); faces = [bm.faces.new(hi), bm.faces.new(lo[::-1])]
        for i in range(n):
            j = (i + 1) % n; faces.append(bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
        if bevel > 0:
            rim = list({e for f in faces for e in f.edges})
            res = bmesh.ops.bevel(bm, geom=rim, offset=bevel, segments=segs, profile=0.5, affect='EDGES', clamp_overlap=True)
            faces = [f for f in set(faces) | set(res['faces']) if f.is_valid]
        self._mat(faces, m, smooth)
        for which, steps in ((1, insets), (-1, bottom_insets)):
            if not steps: continue
            cap = max((f for f in faces if f.is_valid), key=lambda f: (f.normal.z * which > 0.99) * f.calc_area())
            for t, d, mm in steps:
                r = bmesh.ops.inset_region(bm, faces=[cap], thickness=t, depth=d, use_even_offset=True)
                self._mat(r['faces'], m, False); faces += r['faces']
                cap.material_index = mm
        return faces
    def tube(self, a, b, r0, r1=None, seg=10, m=METAL, caps=True, smooth=True):
        bm = self.bm; r1 = r0 if r1 is None else r1
        a, b = Vector(a), Vector(b); ax = b - a
        if ax.length < 1e-6: return None
        q = ax.normalized().to_track_quat('Z', 'Y').to_matrix()
        ang = [i / seg * math.tau for i in range(seg)]
        ra = [bm.verts.new(a + q @ Vector((math.cos(t) * r0, math.sin(t) * r0, 0))) for t in ang]
        rb = [bm.verts.new(b + q @ Vector((math.cos(t) * r1, math.sin(t) * r1, 0))) for t in ang]
        fs = [bm.faces.new((ra[i], ra[(i + 1) % seg], rb[(i + 1) % seg], rb[i])) for i in range(seg)]
        if caps:
            if r0 > 1e-5: fs.append(bm.faces.new(ra[::-1]))
            if r1 > 1e-5: fs.append(bm.faces.new(rb))
        for f in fs[:seg]: f.smooth = smooth
        self._mat(fs, m); return ra, rb
    def box(self, c, size, m=PAINT, rot=0.0, bevel=0.0, segs=1, tilt=None):
        bm = self.bm
        vs = bmesh.ops.create_cube(bm, size=1.0)['verts']
        M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(rot, 4, 'Z')
        if tilt: M = M @ Matrix.Rotation(tilt[1], 4, tilt[0])
        M = M @ Matrix.Diagonal((*size, 1.0))
        bmesh.ops.transform(bm, matrix=M, verts=vs)
        fs = list({f for v in vs for f in v.link_faces})
        if bevel > 0:
            es = list({e for f in fs for e in f.edges})
            res = bmesh.ops.bevel(bm, geom=es, offset=bevel, segments=segs, profile=0.5, affect='EDGES', clamp_overlap=True)
            fs = [f for f in fs if f.is_valid] + res['faces']
        self._mat(fs, m, False); return fs
    def quad(self, c, u, v, normal, m=WINDOW):
        """A flat rectangle centred on c, half-extents u and v (vectors), facing normal."""
        bm = self.bm; c, u, v = Vector(c), Vector(u), Vector(v)
        f = bm.faces.new([bm.verts.new(c + a * u + b * v) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        f.normal_update()
        if f.normal.dot(Vector(normal)) < 0: f.normal_flip()
        f.material_index = m; return f
    def dome(self, c, rx, ry, rz, m=GLASS, seg=12, rings=4, base=True):
        bm = self.bm; c = Vector(c); rows = []
        for k in range(rings + 1):
            ph = k / rings * math.pi / 2
            if k == rings: rows.append([bm.verts.new(c + Vector((0, 0, rz)))]); break
            rows.append([bm.verts.new(c + Vector((math.cos(t) * math.cos(ph) * rx, math.sin(t) * math.cos(ph) * ry, math.sin(ph) * rz)))
                         for t in [i / seg * math.tau for i in range(seg)]])
        fs = []
        for k in range(rings):
            A, B = rows[k], rows[k + 1]
            for i in range(seg):
                j = (i + 1) % seg
                f = bm.faces.new((A[i], A[j], B[j], B[i]) if len(B) > 1 else (A[i], A[j], B[0])); f.smooth = True; fs.append(f)
        if base: fs.append(bm.faces.new(rows[0][::-1]))
        self._mat(fs, m); return fs
    def sphere(self, c, r, m=METAL, seg=12, rings=6, scale=(1, 1, 1)):
        bm = self.bm
        vs = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)['verts']
        bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(c)) @ Matrix.Diagonal((*scale, 1.0)), verts=vs)
        fs = list({f for v in vs for f in v.link_faces})
        self._mat(fs, m, True); return fs
    def lathe(self, prof, seg, m=PAINT, smooth=False, a0=0.0, a1=math.tau, center=(0, 0, 0), axis_z=True):
        """Profile [(r, z)] turned around the z axis (from angle a0 to a1)."""
        bm = self.bm; full = abs(a1 - a0 - math.tau) < 1e-6; cx, cy, cz = center
        n = seg if full else seg + 1
        rings = [[bm.verts.new((cx + r * math.cos(a0 + (a1 - a0) * k / seg), cy + r * math.sin(a0 + (a1 - a0) * k / seg), cz + z)) for k in range(n)] for r, z in prof]
        fs = []
        for p in range(len(prof) - 1):
            A, B = rings[p], rings[p + 1]
            for k in range(seg):
                j = (k + 1) % n
                try: fs.append(bm.faces.new((A[k], A[j], B[j], B[k])))
                except ValueError: pass
        self._mat(fs, m, smooth); return fs
    def truss(self, a, b, w, m=METAL, n=None, r=None):
        """A square lattice girder from a to b, w wide."""
        a, b = Vector(a), Vector(b); ax = b - a; L = ax.length
        if L < 1e-6: return
        q = ax.normalized().to_track_quat('Z', 'Y').to_matrix()
        r = r or w * 0.07; n = n or max(2, round(L / w))
        cs = [q @ Vector((sx * w / 2, sy * w / 2, 0)) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        for c in cs: self.tube(a + c, b + c, r, seg=4, m=m, caps=False, smooth=False)
        for i in range(n):
            p0 = a + ax * (i / n); p1 = a + ax * ((i + 1) / n)
            for k in range(4):
                self.tube(p0 + cs[k], p1 + cs[(k + 1) % 4], r * 0.7, seg=3, m=m, caps=False, smooth=False)

def materials():
    out = []
    for name in MATS:
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        col, emit, rough, metal = LOOK[name]
        m.use_nodes = True
        b = m.node_tree.nodes.get('Principled BSDF')
        b.inputs['Base Color'].default_value = (*col, 1)
        b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
        if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 3.0
        out.append(m)
    return out

def setup():
    sc = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.device = 'CPU'
    sc.render.bake.target = 'VERTEX_COLORS'
    return materials()

def export(parts, path, mats, ao_distance=None):
    """parts: {name: Builder}. Each becomes an object named after its part; occlusion is baked across all of them."""
    sc = bpy.context.scene; obs = []
    for name, B in parts.items():
        bmesh.ops.remove_doubles(B.bm, verts=B.bm.verts, dist=1e-5)
        me = bpy.data.meshes.new(name); B.bm.to_mesh(me); B.bm.free()
        for m in mats: me.materials.append(m)
        ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); obs.append(ob)
    if ao_distance: sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.light_settings.distance = ao_distance
    for ob in obs:
        bpy.context.view_layer.objects.active = ob
        for o in sc.objects: o.select_set(o is ob)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35), keep_sharp_edges=True)
        ca = ob.data.color_attributes.new('ao', 'BYTE_COLOR', 'CORNER'); ob.data.color_attributes.active_color = ca
        bpy.ops.object.bake(type='AO')
    for o in sc.objects: o.select_set(o in obs)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                              export_vertex_color='ACTIVE', export_materials='EXPORT', export_apply=True)
    counts = [(ob.name, len(ob.data.vertices)) for ob in obs]
    for ob in obs:
        me = ob.data; bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    return counts
