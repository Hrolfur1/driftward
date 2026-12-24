# Builds the stations and the jump gate in Blender and saves them as models/world/<name>.glb.
#
#   blender -b --factory-startup -P tools/blender-world.py -- [name ...]
#   node tools/pack-ships.js
#
# Stations are in the units of the game's station drawing before STATION_SCALE: the habitat wheel has a
# radius of about 45, lies in the x-y plane and turns about z. Each station model has three parts the game
# moves on their own: "spin" (the wheels and spokes, which turn), "fixed" (hub, spine, docks, mast) and
# "arrays" (solar wings and radiators, which the game swings to each station's own angle). The mast's
# beacon is added by the game. The gate is one part, "gate", a ring of radius 150 in the x-y plane.
# Materials as in tools/blender_kit.py; "glow" takes each station's or gate's accent colour in the game.
import bpy, math, os, random, sys
sys.path.insert(0, os.path.dirname(__file__))
from blender_kit import Builder, setup, export, PAINT, GLASS, GLOW, METAL, WINDOW, SOLAR

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
OUT = os.path.join(ROOT, 'models', 'world')
ONLY = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAU = math.tau

def wheel(B, rnd, R, band=15.0, depth=12.0, z=0.0, mods=32, lit=0.6):
    """A habitat wheel: a box-section ring with habitat modules on its rim, lit windows and a rail on each face."""
    hw, hd = band / 2, depth / 2
    B.lathe([(R - hw, z - hd), (R + hw, z - hd), (R + hw, z + hd), (R - hw, z + hd), (R - hw, z - hd)], 96, m=PAINT)
    for k in range(mods):
        a = k / mods * TAU; ca, sa = math.cos(a), math.sin(a)
        L = 2 * R * math.sin(TAU / mods / 2) * 0.82
        # modules stand proud of the outer face, alternating heights
        h = 3.0 if k % 2 else 4.2
        B.box((ca * (R + hw + h / 2 - 0.4), sa * (R + hw + h / 2 - 0.4), z), (h, L, depth * 0.86), rot=a, m=PAINT, bevel=0.5)
        # windows: two rows on the outer face of each module
        for row in (-0.25, 0.22):
            for j in range(-2, 3):
                if rnd.random() > lit: continue
                t = a + j * (TAU / mods) * 0.15
                c = (math.cos(t) * (R + hw + h - 0.38), math.sin(t) * (R + hw + h - 0.38), z + row * depth)
                B.quad(c, (-math.sin(t) * 0.7, math.cos(t) * 0.7, 0), (0, 0, 0.55), (math.cos(t), math.sin(t), 0))
        # ribs between modules, and a light on the top face
        tb = a + TAU / mods / 2
        B.box((math.cos(tb) * R, math.sin(tb) * R, z), (band * 1.08, 1.0, depth * 1.08), rot=tb, m=METAL)
        if k % 4 == 0:
            B.box((ca * R, sa * R, z + hd + 0.3), (1.2, 1.2, 0.6), rot=a, m=WINDOW)
    for e in (-1, 1):   # a rail on each face, turned to face outward
        rail = [(R - hw * 0.7, z + e * (hd + 0.4)), (R + hw * 0.7, z + e * (hd + 0.4))]
        B.lathe(rail[::-1] if e > 0 else rail, 96, m=METAL)

def spokes(B, R0, R1, n=4, z=0.0, w=4.0, phase=math.pi / 4):
    for k in range(n):
        a = k / n * TAU + phase; ca, sa = math.cos(a), math.sin(a)
        B.truss((ca * R0, sa * R0, z), (ca * R1, sa * R1, z), w, n=6, r=0.35)
        B.tube((ca * R0, sa * R0, z), (ca * R1, sa * R1, z), w * 0.32, seg=8, m=PAINT)
        for f in (0.3, 0.65):   # elevator cars
            B.box((ca * (R0 + (R1 - R0) * f), sa * (R0 + (R1 - R0) * f), z), (3.0, w * 0.8, w * 0.8), rot=a, m=WINDOW)

def hub(B, rnd, r=18.0, h=14.0, spine=(-32, 30)):
    """The hub: a stack of drums round the axis with docking collars and a spine running up and down."""
    prof = [(0, -h), (r * 0.6, -h), (r * 0.85, -h * 0.75), (r, -h * 0.4), (r, h * 0.4), (r * 0.85, h * 0.75), (r * 0.6, h), (0, h)]
    B.lathe(prof, 40, m=PAINT, smooth=False)
    B.lathe([(r + 0.6, -2.0), (r + 2.2, -1.2), (r + 2.2, 1.2), (r + 0.6, 2.0)], 40, m=METAL)
    for k in range(8):   # docking bay mouths, lit, round the collar
        a = k / 8 * TAU + 0.2
        B.box((math.cos(a) * (r + 2.3), math.sin(a) * (r + 2.3), 0), (0.4, 4.0, 2.2), rot=a, m=GLOW)
    for k in range(20):  # a ring of windows above and below
        a = k / 20 * TAU
        for zz in (-h * 0.25, h * 0.25):
            B.quad((math.cos(a) * (r + 0.05), math.sin(a) * (r + 0.05), zz), (-math.sin(a) * 1.1, math.cos(a) * 1.1, 0), (0, 0, 0.6), (math.cos(a), math.sin(a), 0))
    z0, z1 = spine
    B.tube((0, 0, z0), (0, 0, -h), 4.2, seg=14, m=PAINT)
    B.tube((0, 0, h), (0, 0, z1), 4.2, seg=14, m=PAINT)
    for zz in range(int(z0) + 4, int(-h), 6): B.tube((0, 0, zz - 0.5), (0, 0, zz + 0.5), 5.2, seg=14, m=METAL)
    for zz in range(int(h) + 4, int(z1), 6): B.tube((0, 0, zz - 0.5), (0, 0, zz + 0.5), 5.2, seg=14, m=METAL)
    # docking arms at the bottom of the spine, each with a lit port
    for k in range(3):
        a = k / 3 * TAU + 0.5; ca, sa = math.cos(a), math.sin(a)
        B.truss((0, 0, z0 + 3), (ca * 16, sa * 16, z0 + 3), 2.4, n=4, r=0.25)
        B.tube((ca * 16, sa * 16, z0 + 1), (ca * 16, sa * 16, z0 + 5), 2.6, seg=12, m=PAINT)
        B.tube((ca * 16, sa * 16, z0 + 0.6), (ca * 16, sa * 16, z0 + 1.0), 2.0, seg=12, m=GLOW)
    # comms: a mast to the top of the spine with dishes and whips
    B.tube((0, 0, z1), (0, 0, z1 + 12), 1.4, seg=8, m=METAL)
    for k, zz in enumerate((z1 + 3, z1 + 7)):
        a = k * 2.1 + 0.3; ca, sa = math.cos(a), math.sin(a)
        B.tube((0, 0, zz), (ca * 6, sa * 6, zz), 0.4, seg=5)
        B.lathe([(0.3, 0), (2.0, 0.5), (3.4, 1.6)], 16, m=PAINT, smooth=True, center=(ca * 6, sa * 6, zz))
    for k in range(4):
        a = k / 4 * TAU
        B.tube((0, 0, z1 + 9), (math.cos(a) * 4, math.sin(a) * 4, z1 + 14), 0.18, seg=4)

def arrays(B, rnd, x0=50.0, span=84.0, w=28.0, rad=True):
    """Solar wings on trusses either side of the hub, with radiator fins along the truss."""
    for s in (-1, 1):
        B.truss((s * 18, 0, 0), (s * (x0 + span + 6), 0, 0), 4.0, n=int((x0 + span) / 10), r=0.3)
        for k in range(2):    # two panels a wing, framed and cut into cells
            cx = s * (x0 + span * (0.25 + 0.5 * k)); L = span * 0.48
            B.box((cx, 0, 0), (L, w, 0.5), m=SOLAR)
            B.box((cx, w / 2, 0), (L, 0.8, 0.9), m=METAL); B.box((cx, -w / 2, 0), (L, 0.8, 0.9), m=METAL)
            for j in range(1, 6): B.box((cx - L / 2 + L * j / 6, 0, 0), (0.5, w, 0.75), m=METAL)
            B.box((cx, 0, 0), (L, 0.5, 0.75), m=METAL)
        if rad:
            for j in range(6):   # radiator fins standing off the truss
                xx = s * (24 + j * 4.2)
                B.box((xx, 0, 5.5), (2.6, 3.0, 9.0), m=METAL)
        B.box((s * 21, 0, 0), (6, 6, 6), m=PAINT, bevel=0.6)

def station(kind):
    rnd = random.Random(kind)
    spin, fixed, arr = Builder(), Builder(), Builder()
    if kind == 'station-wheel':
        wheel(spin, rnd, 45); spokes(spin, 20, 37.5)
        hub(fixed, rnd); arrays(arr, rnd)
    elif kind == 'station-twin':
        for z in (-9.0, 9.0):
            wheel(spin, rnd, 43, band=12, depth=8, z=z, mods=28); spokes(spin, 20, 37, n=3, z=z, w=3.2, phase=0.3 if z > 0 else 1.35)
        hub(fixed, rnd, r=17, h=16, spine=(-34, 32)); arrays(arr, rnd, span=78, w=24)
    elif kind == 'station-works':
        wheel(spin, rnd, 40, band=13, depth=11, mods=20, lit=0.45); spokes(spin, 20, 33.5, n=6, w=3.4, phase=0)
        hub(fixed, rnd, r=19, h=13)
        # cargo stacks and tanks clamped round the hub's lower spine
        for k in range(6):
            a = k / 6 * TAU + 0.26; ca, sa = math.cos(a), math.sin(a)
            for j in range(3):
                fixed.box((ca * 9, sa * 9, -18 - j * 4.2), (6, 4, 3.8), rot=a, m=PAINT if j % 2 else METAL, bevel=0.3)
        for s in (-1, 1):
            fixed.sphere((s * 13, 0, 20), 5.5, m=PAINT, seg=16, rings=10)
            fixed.tube((s * 4, 0, 20), (s * 8, 0, 20), 1.2, seg=8)
        # a crane boom over the docks
        fixed.truss((0, 0, -30), (24, 10, -26), 2.0, n=8, r=0.22)
        arrays(arr, rnd, x0=46, span=70, w=26)
    elif kind == 'station-spire':
        wheel(spin, rnd, 40, band=12, depth=10, mods=28); spokes(spin, 19, 34, n=4, w=3.4)
        wheel(spin, rnd, 27, band=7, depth=6, z=16, mods=18); spokes(spin, 6, 23.5, n=3, z=16, w=2.4)
        hub(fixed, rnd, r=16, h=12, spine=(-40, 44))
        for zz, rr in ((-26, 9), (30, 7)):   # spindle bulbs up and down the spine
            fixed.lathe([(0, zz - 5), (rr * 0.7, zz - 4), (rr, zz), (rr * 0.7, zz + 4), (0, zz + 5)], 24, m=PAINT, smooth=True)
        arrays(arr, rnd, x0=48, span=70, w=22)
    return {'spin': spin, 'fixed': fixed, 'arrays': arr}

def gate():
    B = Builder(); R = 150; n = 24
    for k in range(n):
        a0, a1 = k / n * TAU + 0.03, (k + 1) / n * TAU - 0.03
        # a segment of the ring: a thick box-section arc
        B.lathe([(R - 13, -11), (R + 13, -11), (R + 15, 0), (R + 13, 11), (R - 13, 11), (R - 15, 0), (R - 13, -11)], 6, m=PAINT, a0=a0, a1=a1)
        am = (a0 + a1) / 2; ca, sa = math.cos(am), math.sin(am)
        # the emitter on the inner face, glowing in the gate's colour, and a clamp between segments
        B.box((ca * (R - 14.5), sa * (R - 14.5), 0), (2.0, 18, 10), rot=am, m=GLOW)
        tb = (k + 1) / n * TAU; cb, sb = math.cos(tb), math.sin(tb)
        B.box((cb * R, sb * R, 0), (32, 5, 25), rot=tb, m=METAL, bevel=1.0)
        if k % 2 == 0:
            for zz in (-11.5, 11.5): B.box((ca * (R + 6), sa * (R + 6), zz), (8, 22, 1.2), rot=am, m=METAL)
            B.quad((ca * (R + 15.2), sa * (R + 15.2), 0), (-sa * 3, ca * 3, 0), (0, 0, 1.2), (ca, sa, 0))
    # four pylons out from the ring, with lights at their tips
    for k in range(4):
        a = k / 4 * TAU + math.pi / 4; ca, sa = math.cos(a), math.sin(a)
        B.truss((ca * (R + 14), sa * (R + 14), 0), (ca * (R + 60), sa * (R + 60), 0), 8, n=6, r=0.8)
        B.box((ca * (R + 64), sa * (R + 64), 0), (12, 12, 14), rot=a, m=PAINT, bevel=1.2)
        B.sphere((ca * (R + 64), sa * (R + 64), 8), 3, m=WINDOW, seg=8, rings=5)
    return {'gate': B}

def main():
    os.makedirs(OUT, exist_ok=True)
    mats = setup()
    builds = {k: (lambda k=k: station(k)) for k in ('station-wheel', 'station-twin', 'station-works', 'station-spire')}
    builds['gate'] = gate
    for name, fn in builds.items():
        if ONLY and name not in ONLY: continue
        print('built', name, export(fn(), os.path.join(OUT, name + '.glb'), mats, ao_distance=12))

main()
