# Builds a detailed 3D model of every Driftward hull in Blender and saves each as models/ships/<name>.glb.
#
#   node tools/ship-data.js
#   blender -b --factory-startup -P tools/blender-ships.py -- [name ...]
#   node tools/pack-ships.js
#
# Models are in ship units (the hull outline spans about -1..1.4 along x), x forward, z up, y to the left
# (the game's y flipped). Materials are the six of tools/blender_kit.py: "paint" gets the game's own 2D
# painting of the ship laid over it from above; "metal" is bare gunmetal; "glass", "glow", "window" and
# "solar" are what they say. Ambient occlusion is baked into the "ao" colour attribute. Turrets are left
# off: the game adds them so they can aim. A model can be reshaped by hand in Blender and saved over its
# .glb, as long as it keeps those materials and stays inside the hull's outline seen from above.
import bpy, json, math, os, random, sys
sys.path.insert(0, os.path.dirname(__file__))
from blender_kit import Builder, inside, setup, export, PAINT, GLASS, GLOW, METAL, WINDOW, SOLAR

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
OUT = os.path.join(ROOT, 'models', 'ships')
ONLY = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
HZ = 0.1          # half the hull's thickness

def G(x, y, z=0.0): return (x, -y, z)                 # game point to model space
def poly(pts): return [(x, -y) for x, y in pts]

def build(d):
    B = Builder(); hull = d['hull']; size = d['size'] or 16
    big, huge = size >= 30, size >= 90
    tier = 0 if size < 17 else 1 if size < 30 else 2     # how much small detail: a 12-pixel fighter needs little
    rnd = random.Random(d['name'])
    hw = max(abs(y) for _, y in hull); xs = [x for x, _ in hull]; x0, x1 = min(xs), max(xs); L = x1 - x0
    on_hull = lambda x, y: inside((x, y), hull) or any(inside((x, y), h) for h in d['hulls'])
    # parts that a big ship stows before a jump and puts out again after it. Each is its own object, named
    # f<mode>_<n>_<hinge x y z>_<axis x y z>_<amount> in model space: mode r swings it about the axis through
    # the hinge by amount degrees, mode s shrinks it along the axis towards the hinge to amount of its length
    folds = {}
    def fold(mode, hinge, axis, amt):
        if not big: return B
        name = 'f%s_%d_' % (mode, len(folds)) + '_'.join('%g' % round(v, 4) for v in (*hinge, *axis, amt))
        folds[name] = Builder(); return folds[name]
    def edge_y(x, y):   # where a line out from the centre line at x leaves the hull, on the side of y
        ys = [i / 60 * abs(y) for i in range(61) if on_hull(x, i / 60 * abs(y))]
        return (max(ys) if ys else 0.0) * (1 if y >= 0 else -1)

    # ---- main hull: a bevelled lower hull with a seam groove round the deck, and a keel below
    t = min(0.03, hw * 0.12)
    B.prism(poly(hull), -HZ, HZ, bevel=min(0.03, hw * 0.1), segs=2 if tier else 1,
            insets=[(t, -0.006, PAINT), (t * 0.4, 0.006, PAINT)] if tier else [], bottom_insets=[(min(0.05, hw * 0.25), 0.03, METAL)])
    # superstructure: the outline drawn in towards the centre line, standing on the deck, stepped again on top
    cx = (x0 + x1) / 2 + L * 0.04
    sup = [(cx + (x - cx) * 0.78, y * 0.58) for x, y in hull]
    top = HZ + 0.055
    B.prism(poly(sup), HZ - 0.01, top, bevel=0.012 if tier else 0, segs=1, insets=[(min(0.02, hw * 0.08), 0.012, PAINT)] if tier else [])
    deck = lambda x, y: (top + 0.012) if inside((x, y), sup) else HZ if on_hull(x, y) else 0.02
    # a ridge of armour down the spine of a long hull
    if L > 1.5 and hw > 0.2:
        B.box(G(cx, 0, top + 0.02), (L * 0.42, hw * 0.16, 0.03), m=PAINT, bevel=0.008)

    # ---- side hulls, wings and fins
    for h in d['hulls']:
        w = max(abs(h[i][1] - h[i - 1][1]) for i in range(len(h)))
        B.prism(poly(h), -HZ * 0.8, HZ * 0.8, bevel=0.022, insets=[(min(0.03, w * 0.12), -0.005, PAINT), (min(0.02, w * 0.08), 0.03, PAINT)])
    for w in d['wings']:
        # wings fold up at the hull's edge
        wx = sum(p[0] for p in w) / len(w); wy = sum(p[1] for p in w) / len(w)
        W = fold('r', G(wx, edge_y(wx, wy), -0.027), (1, 0, 0), -78 if wy > 0 else 78)
        W.prism(poly(w), -0.05, -0.005, bevel=0.012, segs=1, insets=[(0.02, 0.012, PAINT)] if tier else [])
        # a hardpoint pylon under each wing, and a lit tip
        if tier: W.box(G(wx, wy, -0.06), (0.22, 0.04, 0.03), m=METAL, bevel=0.006)
        tip = max(w, key=lambda p: abs(p[1]))
        W.box(G(tip[0] - 0.03, tip[1] * 0.97, -0.027), (0.05, 0.02, 0.02), m=WINDOW)
    for w in d['fins']:
        B.prism(poly(w), -0.04, 0.0, bevel=0.01, segs=1, insets=[(0.015, 0.01, PAINT)])

    # ---- structure: struts, lattice spine, container ring, sails
    for ax, ay, bx, by, sw in d['spars']:
        B.tube(G(ax, ay), G(bx, by), sw * 0.42, seg=8)
        for k in (0.25, 0.75):
            px, py = ax + (bx - ax) * k, ay + (by - ay) * k
            B.tube(G(px - 0.015 * (bx - ax), py - 0.015 * (by - ay)), G(px + 0.015 * (bx - ax), py + 0.015 * (by - ay)), sw * 0.55, seg=8)
    if d['truss']:
        t0, t1, tw = d['truss']
        B.truss(G(t0, 0, 0), G(t1, 0, 0), tw * 1.6, n=max(3, round((t1 - t0) / (tw * 1.1))), r=max(0.01, tw * 0.05))
        B.tube(G(t0, 0, 0), G(t1, 0, 0), tw * 0.18, seg=8, m=METAL)
    if d['ring']:
        rx, rr, rw, rn = d['ring']; rn = int(rn)
        for k in range(4):
            a = k / 4 * math.tau + math.pi / 4
            B.truss(G(rx, 0, 0), G(rx + math.cos(a) * rr, math.sin(a) * rr, 0), rw * 0.4, n=4)
        for k in range(rn):
            a0, a1 = k / rn * math.tau + 0.05, (k + 1) / rn * math.tau - 0.05; am = (a0 + a1) / 2
            ln = 2 * rr * math.sin((a1 - a0) / 2)
            B.box(G(rx + math.cos(am) * rr, math.sin(am) * rr, 0), (rw * 0.95, ln, rw * 0.8), rot=-am, bevel=rw * 0.08)
        B.lathe([(rr - rw * 0.08, -0.008), (rr + rw * 0.08, -0.008), (rr + rw * 0.08, 0.008), (rr - rw * 0.08, 0.008), (rr - rw * 0.08, -0.008)],
                48, m=METAL, center=G(rx, 0, rw * 0.45))
    for sx, sy, sl, sw in d['sails']:
        sg = 1 if sy >= 0 else -1
        S = fold('s', G(sx, edge_y(sx, sy) * 0.9, 0), (0, 1, 0), 0.06)    # sails concertina in to their mast
        S.tube(G(sx, 0), G(sx, sy + sg * sw / 2), 0.014, seg=6)
        S.box(G(sx, sy, 0.0), (sl, sw, 0.006), m=SOLAR)
        S.box(G(sx, sy, 0.0), (sl * 1.01, 0.012, 0.012), m=METAL)
        S.box(G(sx, sy, 0.0), (0.012, sw * 1.01, 0.012), m=METAL)

    # ---- engines: housing with bands, a flared bell, a dark throat and a hot core; a pylon to the hull
    for ex, ey, er in d['engines']:
        s = 10 if er * size > 3 else 8 if tier else 6
        B.tube(G(ex + er * 1.0, ey), G(ex - er * 0.1, ey), er * 0.7, er * 0.86, seg=s, m=METAL)
        for k in ((0.3, 0.75) if tier else ()):
            xx = ex + er * (1.0 - 1.1 * k)
            B.tube(G(xx + er * 0.06, ey), G(xx - er * 0.06, ey), er * (0.93 - 0.12 * k), seg=s, m=PAINT, caps=False, smooth=True)
        B.tube(G(ex - er * 0.1, ey), G(ex - er * 0.65, ey), er * 0.74, er * 0.96, seg=s, m=METAL, caps=False)
        if tier: B.tube(G(ex - er * 0.62, ey), G(ex - er * 0.1, ey), er * 0.9, er * 0.66, seg=s, m=METAL, caps=False)
        B.tube(G(ex - er * 0.12, ey), G(ex - er * 0.14, ey), er * 0.66, seg=s, m=GLOW)
        if tier: B.tube(G(ex - er * 0.14, ey), G(ex - er * 0.42, ey), er * 0.26, 0.0, seg=s, m=METAL, smooth=True)
        if not on_hull(ex + er, ey):
            ny = ey * 0.6
            B.box(G(ex + er * 0.45, (ey + ny) / 2, 0), (er * 0.9, abs(ey - ny) + er, er * 0.35), m=PAINT, bevel=er * 0.08)

    # ---- cargo pods: banded rounded boxes with end caps, clamped to the hull by a pylon
    for px, py, pl, pw, *_ in d['pods']:
        B.box(G(px, py, 0.0), (pl, pw * 0.94, pw * 0.74), bevel=min(pw, pl) * 0.16, segs=2 if tier > 1 else 1)
        for k in range(1, 4 if tier else 1):
            B.box(G(px - pl / 2 + pl * k / 4, py, 0.0), (pl * 0.035, pw * 0.99, pw * 0.8), m=METAL)
        for e in ((-1, 1) if tier > 1 else ()):
            B.box(G(px + e * pl * 0.5, py, 0.0), (pl * 0.03, pw * 0.7, pw * 0.5), m=METAL)
        if abs(py) > 0.05:
            iy = py - (pw / 2) * (1 if py > 0 else -1)
            B.box(G(px, iy * 0.9, 0.0), (pl * 0.5, max(0.03, abs(iy) * 0.25), pw * 0.3), m=METAL)
    for rx, ry, rl, rw in d['radiators']:
        sg = 1 if ry >= 0 else -1    # radiators swing up flat against the hull
        Rd = fold('r', G(rx, ry - sg * rw / 2, 0.0), (1, 0, 0), -88 if ry > 0 else 88)
        Rd.box(G(rx, ry, 0.0), (rl, rw, 0.012), m=METAL)
        n = 6 if big else 4
        for k in range(1, n):
            Rd.box(G(rx, ry - rw / 2 + rw * k / n, 0.014), (rl * 0.94, 0.006, 0.02), m=METAL)
        Rd.box(G(rx, ry, 0.0), (rl * 1.04, rw * 1.04, 0.006), m=PAINT)
    for dx, dy, dl, dw in d['drills']:
        Dr = fold('s', G(dx - 0.08, dy), (1, 0, 0), 0.3)
        Dr.tube(G(dx, dy), G(dx + dl, dy), dw / 2, 0.0, seg=10, smooth=False, m=METAL)
        for k in range(1, 4):
            fx = dx + dl * k / 4; r = dw / 2 * (1 - k / 4) * 1.07
            Dr.tube(G(fx - 0.006, dy), G(fx + 0.006, dy), r, seg=10, caps=False, m=PAINT)
        B.tube(G(dx - 0.08, dy), G(dx, dy), dw * 0.36, seg=10, m=METAL)
    if d['cutter']:
        kx, ky, kr = d['cutter']; n = 28
        teeth = [(kx + math.cos(k / n * math.tau) * (1.0 if k % 2 else 1.2) * kr, ky + math.sin(k / n * math.tau) * (1.0 if k % 2 else 1.2) * kr) for k in range(n)]
        B.prism(poly(teeth), -0.03, 0.03, m=METAL, bevel=0.004, segs=1, insets=[(kr * 0.25, 0.01, PAINT)])

    # ---- deck parts
    for ax, ay, al, aw in d['armor']:
        z = deck(ax, ay)
        B.box(G(ax, ay, z + 0.012), (al, aw, 0.05), bevel=min(aw, 0.05) * 0.3, segs=1)
        for e in (-0.4, 0.4): B.tube(G(ax + e * al, ay, z + 0.035), G(ax + e * al, ay, z + 0.045), 0.012, seg=6)
    for d0, d1, dw, dy, da in d['decks']:
        cx2 = (d0 + d1) / 2; z = deck(cx2, dy)
        B.box(G(cx2, dy, z + 0.004), (d1 - d0, dw * 2, 0.02), rot=-da)
        n = max(6, int((d1 - d0) / 0.08))
        for i in range(n):
            xx = d0 + (i + 0.5) * (d1 - d0) / n
            for e in (-0.9, 0.9): B.box(G(xx, dy + e * dw, z + 0.016), (0.015, 0.015, 0.004), m=WINDOW)
    for hx, hy, hl, hw2 in d['hangars']:
        z = deck(hx, hy)
        B.box(G(hx, hy, z + 0.018), (hl * 0.9, hw2 * 0.5, 0.006), m=GLOW)
        B.box(G(hx, hy, z + 0.008), (hl, hw2, 0.02), m=METAL)
    for gx, gy, gl in d['guns']:
        z = deck(gx, gy) + 0.03
        Gn = fold('s', G(gx + gl * 0.3, gy, z), (1, 0, 0), 0.25)     # barrels run back into the breech
        Gn.tube(G(gx + gl * 0.3, gy, z), G(gx + gl, gy, z), 0.024, seg=6)
        B.tube(G(gx, gy, z), G(gx + gl * 0.3, gy, z), 0.024, seg=6)
        if tier: Gn.tube(G(gx + gl * 0.6, gy, z), G(gx + gl * 0.62, gy, z), 0.034, seg=6, caps=False)
        Gn.tube(G(gx + gl * 0.93, gy, z), G(gx + gl, gy, z), 0.034, seg=6)
        B.box(G(gx + gl * 0.17, gy, z), (gl * 0.35, 0.1, 0.07), m=PAINT, bevel=0.012)
        if tier: B.box(G(gx + gl * 0.17, gy, z + 0.04), (gl * 0.2, 0.05, 0.012), m=METAL)
    if d['dish']:
        dx, dy, dr = d['dish']; z = deck(dx, dy)
        Ds = fold('r', G(dx, dy, z + 0.02), (0, 1, 0), 80)            # the dish tips down onto the deck
        Ds.tube(G(dx, dy, z), G(dx, dy, z + 0.08), dr * 0.18, seg=8)
        Ds.lathe([(dr * 0.08, z + 0.08), (dr * 0.5, z + 0.095), (dr, z + 0.14)], 20, m=PAINT, smooth=True, center=G(dx, dy, 0))
        Ds.lathe([(dr, z + 0.14), (dr * 0.5, z + 0.105), (dr * 0.08, z + 0.09)], 20, m=METAL, smooth=True, center=G(dx, dy, 0))
        Ds.tube(G(dx, dy, z + 0.08), G(dx, dy, z + 0.08 + dr * 0.9), 0.008, seg=5)
        Ds.sphere(G(dx, dy, z + 0.08 + dr * 0.9), 0.016, m=GLOW, seg=6, rings=4)
    for mx, my, ml, ma in d['masts']:
        z = deck(mx, my) + 0.01
        Ms = fold('s', G(mx, my, z), (math.cos(ma), -math.sin(ma), 0), 0.12)   # masts telescope in
        Ms.tube(G(mx, my, z), G(mx + math.cos(ma) * ml, my + math.sin(ma) * ml, z + 0.01), 0.01, seg=5)
        B.box(G(mx, my, z), (0.04, 0.04, 0.02), m=METAL)

    # ---- bridge: a raised tower with a glass canopy
    bx, by, bl, bw = d['bridge']
    zc = deck(bx, by)
    if big:
        B.box(G(bx - bl * 0.05, by, zc + 0.02), (bl * 0.9, bw * 0.9, 0.04), m=PAINT, bevel=0.01)
        zc += 0.04
    B.dome(G(bx, by, zc - 0.004), bl / 2, bw / 2, min(0.08, bw * 0.32), m=GLASS)

    # ---- small details, more on bigger hulls: thruster quads, pipes, vents, sensors, hatches, windows
    # attitude thrusters at the four corners of the hull
    for fx in ((x1 - L * 0.18, x0 + L * 0.12) if tier else ()):
        ys = [y for y in [i / 30 * hw for i in range(31)] if inside((fx, y), hull)]
        if not ys: continue
        yy = max(ys) * 0.92
        for my in (1, -1):
            B.box(G(fx, yy * my, HZ * 0.4), (0.05, 0.05, 0.04), m=METAL)
            B.tube(G(fx, yy * my, HZ * 0.4), G(fx, (yy + 0.045) * my, HZ * 0.4), 0.011, 0.016, seg=6, m=METAL, caps=False)
    # pipes along the superstructure flanks, held by clamps
    if tier and L * hw > 0.3:
        px0, px1 = cx - L * 0.28, cx + L * 0.2
        ys = [y for y in [i / 30 * hw for i in range(31)] if inside((px0, y), sup) and inside((px1, y), sup)]
        if ys:
            py = max(ys) * 0.96
            for my in (1, -1):
                B.tube(G(px0, py * my, HZ + 0.012), G(px1, py * my, HZ + 0.012), 0.011, seg=6)
                for k in range(int((px1 - px0) / 0.3) + 1):
                    B.box(G(px0 + k * 0.3, py * my, HZ + 0.012), (0.012, 0.03, 0.03), m=METAL)
    # vent grilles, hatches and sensor domes scattered over the superstructure, clear of the bridge and deck parts
    taken = [(bx, by, bl / 2 + 0.05, bw / 2 + 0.05)] + [(a, b, l / 2, w / 2) for a, b, l, w in d['armor']]
    taken += [((a + b2) / 2, y, (b2 - a) / 2, w) for a, b2, w, y, _ in d['decks']]
    free = lambda x, y, l, w: (all(inside((x + sx * l, y + sy * w), sup) for sx in (-1, 1) for sy in (-1, 1))
                               and not any(abs(x - a) < l + c and abs(y - b) < w + e for a, b, c, e in taken))
    n = (int(2 + 6 * L * hw) + (4 if big else 0)) if tier else 1
    for _ in range(n * 8):
        if n <= 0: break
        kind = rnd.random(); x = rnd.uniform(x0, x1); y = rnd.uniform(0, hw * 0.55)
        l, w = rnd.uniform(0.06, 0.14), rnd.uniform(0.04, 0.08)
        if not free(x, y, l / 2, w / 2): continue
        for my in ((1, -1) if y > 0.03 else (1,)):
            yy = y * my; z = top + 0.012
            if kind < 0.4:                       # vent grille: slats in a frame
                B.box(G(x, yy, z + 0.004), (l, w, 0.008), m=METAL)
                for i in range(3): B.box(G(x - l / 2 + l * (i + 0.5) / 3, yy, z + 0.01), (l / 3 * 0.4, w * 0.9, 0.008), m=METAL)
            elif kind < 0.7:                     # hatch plate with a handle
                B.box(G(x, yy, z + 0.003), (l, w, 0.006), m=PAINT)
                B.box(G(x, yy, z + 0.008), (l * 0.3, 0.008, 0.004), m=METAL)
            elif kind < 0.85:                    # equipment box
                B.box(G(x, yy, z + 0.015), (l, w, 0.03), m=PAINT, bevel=0.004)
            else:                                # sensor dome
                B.dome(G(x, yy, z), w * 0.4, w * 0.4, w * 0.35, m=METAL, seg=8, rings=3)
        taken.append((x, y, l / 2, w / 2)); taken.append((x, -y, l / 2, w / 2)); n -= 1
    # lit windows along both flanks of a big hull, and along the superstructure
    if size >= 24:
        sp = 0.05 if huge else 0.07
        for outline, z, h in ((hull, 0.0, 0.016), (sup, HZ + 0.025, 0.012)):
            o2 = poly(outline)
            if sum(o2[i - 1][0] * o2[i][1] - o2[i][0] * o2[i - 1][1] for i in range(len(o2))) < 0: o2 = o2[::-1]
            for i in range(len(o2)):
                (ax, ay), (bx2, by2) = o2[i], o2[(i + 1) % len(o2)]
                ex, ey = bx2 - ax, by2 - ay; el = math.hypot(ex, ey)
                if el < sp * 2 or abs(ex) < el * 0.6: continue          # windows run along the flanks, not across the bow
                ux, uy = ex / el, ey / el; nx, ny = uy, -ux
                for j in range(1, int(el / sp)):
                    if rnd.random() < 0.3: continue
                    px, py = ax + ux * j * sp, ay + uy * j * sp
                    B.quad((px + nx * 0.002, py + ny * 0.002, z), (ux * sp * 0.28, uy * sp * 0.28, 0), (0, 0, h / 2), (nx, ny, 0))
    return {d['name']: B, **folds}

def main():
    data = json.load(open(os.path.join(ROOT, 'models', 'ships.json')))
    os.makedirs(OUT, exist_ok=True)
    mats = setup()
    for d in data:
        if ONLY and d['name'] not in ONLY: continue
        counts = export(build(d), os.path.join(OUT, d['name'] + '.glb'), mats, ao_distance=0.3)
        print('built', d['name'], counts)

main()
