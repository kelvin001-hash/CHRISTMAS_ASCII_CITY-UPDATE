#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CHRISTMAS NIGHT CITY 3D
A big walkable 3D city at night, drawn entirely with glowing ASCII characters.
Walk, turn 360 degrees, look up at glass towers, open the city map.
"""
import os, sys, math, time, random, argparse, glob
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
try:
    import fastcore
except Exception:
    fastcore = None

# ----------------------------------------------------------------- constants
P, BLK, NB = 18, 12, 12          # period (sidewalk+road+sidewalk+block), block size, blocks per side
N = P * NB                       # city is N x N cells, 1 cell = 4 metres  (864 m square)
EYE = 0.40                       # eye height 1.6 m
MAXD = 72.0
FOGD = 95.0
FOV = math.radians(80)
TF = math.tan(FOV / 2)
FOGC = np.array([0.20, 0.17, 0.36], np.float32)
RAMP = np.frombuffer(b" .,:;+=*#%@", np.uint8)
WARM = np.array([1.0, 0.72, 0.40], np.float32)
AVE = ["Holly Ave", "Ivy Ave", "Mistletoe Ave", "Candle Ave", "Carol Ave", "Tinsel Ave",
       "Jingle Ave", "Garland Ave", "Sleigh Ave", "Frost Ave", "Star Ave", "Snowfall Ave"]
ST = ["1st Street", "2nd Street", "3rd Street", "4th Street", "5th Street", "6th Street",
      "7th Street", "8th Street", "9th Street", "10th Street", "11th Street", "12th Street"]

_LET = {
 "H": ["X...X", "X...X", "X...X", "XXXXX", "X...X", "X...X", "X...X"],
 "O": [".XXX.", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX."],
 "T": ["XXXXX", "..X..", "..X..", "..X..", "..X..", "..X..", "..X.."],
 "E": ["XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "XXXXX"],
 "L": ["X....", "X....", "X....", "X....", "X....", "X....", "XXXXX"],
}
FONT = np.array([[[c == "X" for c in row] for row in _LET[ch]] for ch in "HOTEL"], bool)


def hsh(a, b, c=0):
    a = np.asarray(a, dtype=np.int64); b = np.asarray(b, dtype=np.int64); c = np.asarray(c, dtype=np.int64)
    h = ((a * 73856093) ^ (b * 19349663) ^ (c * 83492791)) & 0x7fffffff
    h = (((h ^ (h >> 13)) * 1274126177) & 0x7fffffff)
    return ((h >> 7) & 0xffff) / 65536.0


# ----------------------------------------------------------------- the world
class World:
    def __init__(s, seed=7):
        rng = random.Random(seed)
        s.H = np.zeros((N, N), np.float32)
        s.STY = np.zeros((N, N), np.int8)      # 0 glass 1 brick 2 concrete 3 art-deco 4 hotel
        s.LOT = np.zeros((N, N), np.int32)
        s.park = np.zeros((N, N), bool)
        s.plaza = np.zeros((N, N), bool)
        s.cb = cb = NB // 2
        s.labels = []                          # (x, y, text) for the map
        s.park_trees = []
        lot = [1]

        def make_lot(x, y, w, h, bx, by):
            core = max(0.0, 1.0 - math.hypot(bx - cb, by - cb) / (NB * 0.55))
            if rng.random() < 0.12 + 0.75 * core:
                sty = 0
                ht = 5 + core * 30 * rng.uniform(0.4, 1.2) + rng.uniform(0, 6)
            else:
                sty = rng.choice([1, 1, 2, 3])
                ht = rng.uniform(2.2, 5.0) + core * 9 * rng.random()
            ht = min(ht, 46.0)
            s.H[y:y + h, x:x + w] = ht
            if ht > 9 and w >= 6 and h >= 6:
                s.H[y + 1:y + h - 1, x + 1:x + w - 1] += ht * 0.18
                if ht > 18 and w >= 7 and h >= 7:
                    s.H[y + 2:y + h - 2, x + 2:x + w - 2] += ht * 0.14
            s.STY[y:y + h, x:x + w] = sty
            s.LOT[y:y + h, x:x + w] = lot[0]
            lot[0] += 1

        def split(x, y, w, h, depth, bx, by):
            if (w >= 8 or h >= 8) and depth < 3 and rng.random() < 0.85:
                if w >= h:
                    cut = rng.randint(4, w - 4)
                    split(x, y, cut, h, depth + 1, bx, by); split(x + cut, y, w - cut, h, depth + 1, bx, by)
                else:
                    cut = rng.randint(4, h - 4)
                    split(x, y, w, cut, depth + 1, bx, by); split(x, y + cut, w, h - cut, depth + 1, bx, by)
            else:
                make_lot(x, y, w, h, bx, by)

        for by in range(NB):
            for bx in range(NB):
                x0, y0 = bx * P + 6, by * P + 6
                if (bx, by) == (cb, cb):
                    s.plaza[y0:y0 + BLK, x0:x0 + BLK] = True
                    s.park[y0:y0 + BLK, x0:x0 + BLK] = True
                    s.labels.append((x0 + 6, y0 + 6, "Christmas Square"))
                elif (bx, by) == (cb + 1, cb):
                    s.hotel = (x0, y0, x0 + BLK, y0 + BLK)
                    s.H[y0:y0 + BLK, x0:x0 + BLK] = 12.0
                    s.H[y0 + 2:y0 + 10, x0 + 2:x0 + 10] = 14.5
                    s.H[y0 + 4:y0 + 8, x0 + 4:x0 + 8] = 17.0
                    s.STY[y0:y0 + BLK, x0:x0 + BLK] = 4
                    s.LOT[y0:y0 + BLK, x0:x0 + BLK] = lot[0]; lot[0] += 1
                    s.labels.append((x0 + 6, y0 + 6, "Grand Noel Hotel"))
                elif rng.random() < 0.09:
                    s.park[y0:y0 + BLK, x0:x0 + BLK] = True
                    s.labels.append((x0 + 6, y0 + 6, "Park"))
                    for _ in range(26):
                        s.park_trees.append((x0 + rng.uniform(0.7, BLK - 0.7), y0 + rng.uniform(0.7, BLK - 0.7), rng.uniform(0.8, 1.3)))
                else:
                    split(x0, y0, BLK, BLK, 0, bx, by)

        # padded arrays for the raycaster (border = tall wall of towers)
        s.Hp = np.full((N + 2, N + 2), 38.0, np.float32); s.Hp[1:-1, 1:-1] = s.H
        s.STYp = np.zeros((N + 2, N + 2), np.int8); s.STYp[1:-1, 1:-1] = s.STY
        s.LOTp = np.zeros((N + 2, N + 2), np.int32); s.LOTp[1:-1, 1:-1] = s.LOT

        # street furniture
        lamps, trees, sigs = [], [], []
        for k in range(NB):
            base = k * P
            for b in range(NB):
                for t in (7.5, 10.5, 13.5, 16.5):
                    for off in (0.5, 5.5):
                        lamps.append((base + off, b * P + t)); lamps.append((b * P + t, base + off))
                for t in (9.0, 15.0):
                    for off in (0.5, 5.5):
                        if rng.random() < 0.6: trees.append((base + off, b * P + t, rng.uniform(0.8, 1.15)))
                        if rng.random() < 0.6: trees.append((b * P + t, base + off, rng.uniform(0.8, 1.15)))
        for kx in range(NB):
            for ky in range(NB):
                for ox in (0.15, 5.85):
                    for oy in (0.15, 5.85):
                        sigs.append((kx * P + ox, ky * P + oy, kx, ky))
        cx = cb * P + 12
        for i in range(14):
            a = i / 14 * 2 * math.pi
            trees.append((cx + 5.0 * math.cos(a), cx + 5.0 * math.sin(a), 0.9))
        for (x, y, h) in s.park_trees: trees.append((x, y, h))
        s.lamps = np.array(lamps, np.float32)
        s.trees = np.array(trees, np.float32)
        s.sigs = np.array(sigs, np.float32)
        s.big_tree = (cx, cx)

    def blocked(s, x, y, r=0.2):
        for dx in (-r, r):
            for dy in (-r, r):
                ix, iy = int(math.floor(x + dx)), int(math.floor(y + dy))
                if ix < 0 or iy < 0 or ix >= N or iy >= N or s.H[iy, ix] > 0:
                    return True
        return False

    def name_at(s, x, y):
        xt, yt = x % P, y % P
        kx, ky = min(int(x // P), NB - 1), min(int(y // P), NB - 1)
        if xt < 6 and yt < 6: return "%s / %s" % (AVE[kx], ST[ky])
        if xt < 6: return AVE[kx]
        if yt < 6: return ST[ky]
        ix, iy = int(min(max(x, 0), N - 1)), int(min(max(y, 0), N - 1))
        if s.plaza[iy, ix]: return "Christmas Square"
        if s.H[iy, ix] > 0 and s.STY[iy, ix] == 4: return "Grand Noel Hotel"
        if s.park[iy, ix]: return "Park (%s / %s)" % (AVE[kx], ST[ky])
        return "%s block, %s" % (AVE[kx], ST[ky])

    def map_image(s):
        yy, xx = np.mgrid[0:N, 0:N]; xt, yt = xx % P, yy % P
        road = ((xt >= 1) & (xt < 5)) | ((yt >= 1) & (yt < 5))
        sidew = (~road) & ((xt < 1) | ((xt >= 5) & (xt < 6)) | (yt < 1) | ((yt >= 5) & (yt < 6)))
        img = np.zeros((N, N, 3), np.float32); img[:] = (22, 26, 40)
        img[sidew] = (105, 112, 130); img[road] = (52, 55, 70)
        pal = np.array([(60, 140, 205), (185, 95, 75), (150, 150, 165), (205, 175, 110), (235, 60, 60)], np.float32)
        b = s.H > 0
        shade = (0.55 + 0.45 * np.minimum(s.H / 30.0, 1.0))[..., None]
        img[b] = (pal[s.STY] * shade)[b]
        img[s.park] = (40, 125, 62); img[s.plaza] = (215, 180, 60)
        arr = np.clip(img, 0, 255).astype(np.uint8)
        return arr


# ----------------------------------------------------------------- traffic
CT = 41.0   # signal cycle: H green 16, amber 2.5, all-red 2, V green 16, amber 2.5, all-red 2


def sig_t(kx, ky, T): return (T + 3.0 * (kx + ky)) % CT
def light_H(kx, ky, T):
    t = sig_t(kx, ky, T); return 0 if t < 16 else (1 if t < 18.5 else 2)       # 0 green 1 amber 2 red
def light_V(kx, ky, T):
    t = sig_t(kx, ky, T); return 0 if 20.5 <= t < 36.5 else (1 if 36.5 <= t < 39 else 2)
def walk_rem(o, kx, ky, T):
    """seconds the pedestrian crossing is still safe (0 = don't go)."""
    t = sig_t(kx, ky, T)
    if o == 0:   # walking along x, crossing the vertical road (V cars)
        if t < 20.5: return 20.5 - t
        if t >= 39: return (CT - t) + 20.5
        return 0.0
    return (CT - t) if t >= 18.5 else 0.0


class Veh:
    __slots__ = ("ax", "k", "lane", "dir", "s", "v", "vmax", "L", "W", "Ht", "kind", "col", "x", "y")


class Ped:
    __slots__ = ("o", "line", "dir", "s", "v", "cross", "ck", "wait", "n", "offs", "cols", "hat", "bag", "x", "y", "ph")


CAR_COLS = [(0.8, 0.1, 0.1), (0.1, 0.3, 0.8), (0.85, 0.85, 0.9), (0.15, 0.15, 0.18), (0.1, 0.55, 0.3), (0.6, 0.6, 0.65), (0.9, 0.5, 0.1)]
PED_COLS = [(0.9, 0.15, 0.15), (0.15, 0.65, 0.25), (0.2, 0.4, 0.95), (0.95, 0.8, 0.2), (0.9, 0.9, 0.95), (0.7, 0.3, 0.85), (0.95, 0.5, 0.15)]


class Traffic:
    def __init__(s, rng):
        s.rng = rng
        s.cars, s.peds = [], []
        for ax in (0, 1):
            for k in range(NB):
                for lane_off, d in ((1.5, 1), (2.5, 1), (3.5, -1), (4.5, -1)):
                    if ax == 1: d = -d       # vertical: northbound (-y) on low x (left-hand traffic)
                    n = 5 if abs(k - NB // 2) <= 2 else 3
                    sp = (N + 8) / n
                    for i in range(n):
                        c = Veh(); c.ax, c.k, c.dir = ax, k, d
                        c.lane = k * P + lane_off
                        c.s = -4 + (i + rng.random() * 0.5) * sp
                        r = rng.random()
                        if r < 0.10: c.kind, c.L, c.W, c.Ht, c.vmax, c.col = "bus", 2.7, 0.62, 0.72, 1.7, (0.8, 0.12, 0.12)
                        elif r < 0.25: c.kind, c.L, c.W, c.Ht, c.vmax, c.col = "taxi", 1.05, 0.46, 0.36, 2.3, (0.95, 0.8, 0.1)
                        elif r < 0.35: c.kind, c.L, c.W, c.Ht, c.vmax, c.col = "van", 1.3, 0.5, 0.5, 2.0, rng.choice(CAR_COLS)
                        else: c.kind, c.L, c.W, c.Ht, c.vmax, c.col = "car", 1.05, 0.46, 0.36, rng.uniform(1.9, 2.6), rng.choice(CAR_COLS)
                        c.v = 0.0
                        s.upd_xy(c); s.cars.append(c)
        for _ in range(1150):
            s.peds.append(s.new_ped())

    @staticmethod
    def upd_xy(c):
        if c.ax == 0: c.x, c.y = c.s, c.lane
        else: c.x, c.y = c.lane, c.s

    def new_ped(s):
        r = s.rng; p = Ped()
        p.o = r.randint(0, 1); kr = r.randint(0, NB - 1); sd = r.randint(0, 1)
        p.line = kr * P + (0.5 if sd == 0 else 5.5) + r.uniform(-0.25, 0.25)
        p.dir = r.choice((-1, 1)); p.s = r.uniform(1, N - 1); p.v = r.uniform(0.30, 0.50)
        p.cross = False; p.ck = 0; p.wait = r.uniform(0, 3) if r.random() < 0.2 else 0.0
        m = p.s % P
        if 1.0 <= m < 5.0: p.cross = True; p.ck = int(p.s // P)
        p.n = r.choice((1, 1, 1, 2, 2, 3)); p.offs = [0.0, 0.17, -0.17][:p.n]
        p.cols = [r.choice(PED_COLS) for _ in range(p.n)]
        p.hat = [r.random() < 0.3 for _ in range(p.n)]; p.bag = [r.random() < 0.25 for _ in range(p.n)]
        p.ph = r.random() * 6
        s.ped_xy(p); return p

    @staticmethod
    def ped_xy(p):
        if p.o == 0: p.x, p.y = p.s, p.line
        else: p.x, p.y = p.line, p.s

    def update(s, dt, T, plx, ply):
        groups = {}
        for c in s.cars: groups.setdefault((c.ax, c.k, c.lane, c.dir), []).append(c)
        for lst in groups.values():
            lst.sort(key=lambda c: c.s * c.dir)
            for i, c in enumerate(lst):
                vt = c.vmax; d = c.dir
                if i + 1 < len(lst):
                    ld = lst[i + 1]
                    gap = (ld.s - c.s) * d - (ld.L + c.L) * 0.5
                    vt = min(vt, math.sqrt(6.0 * max(gap - 0.25, 0.0)))
                front = c.s + d * c.L * 0.5
                if d > 0:
                    k0 = math.ceil((front + 0.08 - 1e-9) / P); line = k0 * P - 0.08; dist = line - front
                else:
                    k0 = math.floor((front - 6.08) / P); line = k0 * P + 6.08; dist = front - line
                if 0 <= k0 < NB and dist < 8:
                    kx, ky = (k0, c.k) if c.ax == 0 else (c.k, k0)
                    st = (light_H if c.ax == 0 else light_V)(kx, ky, T)
                    if st == 2 or (st == 1 and dist > 0.9 + c.v * 0.5):
                        vt = min(vt, math.sqrt(6.0 * max(dist - 0.12, 0.0)))
                # player in the way?
                lat = abs((plx if c.ax == 1 else ply) - c.lane); ah = ((ply if c.ax == 1 else plx) - c.s) * d
                if lat < 0.55 and 0 < ah < 3.0:
                    vt = min(vt, math.sqrt(6.0 * max(ah - c.L * 0.5 - 0.35, 0.0)))
                dv = vt - c.v
                c.v += max(-4.5 * dt, min(1.8 * dt, dv))
                c.s += d * c.v * dt
                if c.s > N + 4: c.s -= N + 8
                elif c.s < -4: c.s += N + 8
                s.upd_xy(c)
        # pedestrians: only simulate those near the player
        near = [p for p in s.peds if abs(p.x - plx) < 80 and abs(p.y - ply) < 80]
        for p in near: s.ped_step(p, dt, T)

    def ped_step(s, p, dt, T):
        r = s.rng
        if p.wait > 0: p.wait -= dt; return
        step = p.v * dt; sx = p.s
        if sx < 0.6: p.dir = 1
        elif sx > N - 0.6: p.dir = -1
        dr = p.dir; li = int(p.line // P)
        if p.cross:
            sx += dr * step; k = p.ck
            ex = k * P + 5.0 if dr > 0 else k * P + 1.0
            if (dr > 0 and sx >= ex) or (dr < 0 and sx <= ex):
                p.cross = False
                if r.random() < 0.4:
                    nl = k * P + (5.5 if dr > 0 else 0.5) + r.uniform(-0.25, 0.25)
                    p.s, p.line = p.line, nl; p.o = 1 - p.o; p.dir = r.choice((-1, 1))
                    s.ped_xy(p); return
            p.s = sx; s.ped_xy(p); return
        if dr > 0: k = math.ceil((sx - 1.0) / P - 1e-9); gate = k * P + 1.0
        else: k = math.floor((sx - 5.0) / P + 1e-9); gate = k * P + 5.0
        if 0 <= k < NB:
            dist = (gate - sx) * dr
            if dist <= step + 1e-6:
                rem = walk_rem(0, k, li, T) if p.o == 0 else walk_rem(1, li, k, T)
                if rem >= 4.0 / p.v + 0.8:
                    p.cross = True; p.ck = k; p.s = gate + dr * 0.01
                else:
                    p.s = gate - dr * 0.03; p.wait = 0.3
                s.ped_xy(p); return
        p.s = sx + dr * step
        if r.random() < 0.0008: p.wait = r.uniform(3, 9)
        s.ped_xy(p)


# ----------------------------------------------------------------- renderer
class GlyphCache(dict):
    def __init__(s, font): super().__init__(); s.font = font; import pygame; s.pg = pygame
    def __missing__(s, key):
        code, q = key >> 12, key & 0xfff
        r, g, b = ((q >> 8) & 15) * 17, ((q >> 4) & 15) * 17, (q & 15) * 17
        surf = s.font.render(chr(code), True, (r, g, b), (0, 0, 0)).convert()
        surf.set_colorkey((0, 0, 0))
        s[key] = surf; return surf


class App:
    def __init__(s, args):
        import pygame
        s.pg = pygame; s.args = args
        os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
        pygame.init()
        s.audio_ok = False
        if not args.no_music:
            try:
                pygame.mixer.init(); s.audio_ok = True
            except Exception as e:
                print("Audio unavailable:", e)
        if args.fullscreen:
            s.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN); s.fullscreen = True
        else:
            if args.size: w, h = (int(v) for v in args.size.lower().split("x"))
            else:
                info = pygame.display.Info(); w, h = int(info.current_w * 0.92), int(info.current_h * 0.86)
            s.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE); s.fullscreen = False
        pygame.display.set_caption("Night City - V8 turbo")
        s.fast = bool(fastcore is not None and fastcore.OK and not args.no_turbo)
        if s.fast:
            try:
                f_ = pygame.font.Font(None, 34)
                s.screen.fill((0, 0, 0))
                s.screen.blit(f_.render("Preparing the turbo renderer (first run only, about 20-40 seconds)...", True, (190, 230, 255)), (40, 40))
                pygame.display.flip(); pygame.event.pump()
                fastcore.warmup(FONT)
            except Exception as e:
                print("Turbo renderer unavailable:", e); s.fast = False
        s.auto = not args.cols_set
        s.presets = [200, 240, 300, 360, 420, 480]
        if args.cols_set: pass
        else: args.cols = 360 if s.fast else 240
        s.rng = random.Random(args.seed)
        print("Building city...", flush=True)
        s.world = World(args.seed)
        s.traffic = Traffic(s.rng)
        s.mapimg = s.world.map_image()
        s.mapsurf = pygame.surfarray.make_surface(np.ascontiguousarray(s.mapimg.transpose(1, 0, 2)))
        cb = s.world.cb
        s.px, s.py = cb * P + 3.0, cb * P + 15.5
        s.yaw, s.pitch = 0.0, 0.0
        s.lastpx, s.lastpy = s.px, s.py
        s.map_mode = 1            # 0 off, 1 minimap, 2 big map
        s.glow = (not args.no_glow) and args.glow
        s.help = False
        s.paused = False
        s.T = 0.0
        s.mouse_free = False
        s.esc_t = -10.0
        s.snow = np.zeros((900, 3), np.float32)
        nr = np.random.RandomState(3)
        s.snow[:, 0] = nr.uniform(-14, 14, 900); s.snow[:, 1] = nr.uniform(-14, 14, 900); s.snow[:, 2] = nr.uniform(0, 7, 900)
        s.setup_screen()
        s.start_music()
        s.grab(True)

    # -------------------------------------------------------------- setup
    def setup_screen(s):
        pg = s.pg
        s.W, s.Hh = s.screen.get_size()
        names = ("consolas", "lucidaconsole", "dejavusansmono", "liberationmono", "couriernew", "menlo")
        path = None
        for n in names:
            path = pg.font.match_font(n)
            if path: break
        bundled = os.path.join(HERE, "assets", "fonts", "DejaVuSansMono.ttf")
        if not path: path = bundled
        s.C = max(120, int(s.args.cols)); s.R = int(round(s.C * 9 / 16))
        s.cell = max(3, min(s.W // s.C, s.Hh // s.R))
        s.cw = s.ch = s.cell
        s.ox = (s.W - s.C * s.cell) // 2; s.oy = (s.Hh - s.R * s.cell) // 2
        s.hf = (s.C / 2) / TF
        s.FY = s.hf
        s.camx = (2 * (np.arange(s.C) + 0.5) / s.C - 1).astype(np.float64)
        s.dith = np.zeros((s.R, s.C), np.float32)
        cl = s.cell
        yy, xx = np.mgrid[0:cl, 0:cl]
        dist = np.hypot(xx - (cl - 1) / 2, yy - (cl - 1) / 2)
        tile = (np.clip((cl * 0.46 - dist) / 0.9 + 0.5, 0, 1) * 255).astype(np.uint8)
        m = np.tile(tile, (s.R, s.C))
        s.mask = pg.surfarray.make_surface(np.ascontiguousarray(np.stack([m, m, m], -1).transpose(1, 0, 2)))
        s.gsmall = pg.Surface((s.C, s.R))
        s.fl = np.zeros((s.R, s.C), np.bool_); s.refl = np.zeros((s.R, s.C), np.float32); s.rects = None
        s.small = pg.Surface((s.C, s.R))
        s.hud_font = pg.font.Font(path, max(13, int(s.Hh / 62)))
        s.map_font = pg.font.Font(path, max(10, int(s.Hh / 90)))
        s.vcache = {}

    def start_music(s):
        s.music_on = False; s.muted = False; s.vol = 0.55
        if not s.audio_ok: return
        files = sorted(glob.glob(os.path.join(HERE, "assets", "audio", "*.mp3")))
        if not files: s.music_msg = "no mp3 in assets/audio"; return
        try:
            s.pg.mixer.music.load(files[0]); s.pg.mixer.music.set_volume(s.vol)
            s.pg.mixer.music.play(-1); s.music_on = True
        except Exception as e:
            print("Music failed:", e)

    def toggle_music(s):
        if not s.audio_ok: return
        if s.music_on: s.pg.mixer.music.pause(); s.music_on = False
        else: s.pg.mixer.music.unpause(); s.music_on = True

    def set_volume(s, d):
        if not s.audio_ok: return
        s.vol = min(1, max(0, s.vol + d)); s.muted = False; s.pg.mixer.music.set_volume(s.vol)

    def toggle_mute(s):
        if not s.audio_ok: return
        s.muted = not s.muted; s.pg.mixer.music.set_volume(0 if s.muted else s.vol)

    def grab(s, on):
        s.pg.event.set_grab(on); s.pg.mouse.set_visible(not on)
        s.pg.mouse.get_rel()

    # -------------------------------------------------------------- shading helpers
    def lum_code(s, L, r0=0):
        n = len(RAMP)
        d = s.dith[r0:r0 + L.shape[0]] if L.ndim == 2 else 0.5
        return RAMP[np.clip(np.floor(L * (n - 1) + d).astype(np.int32), 0, n - 1)]

    def sky(s, T, hor):
        C, R, FY = s.C, s.R, s.FY
        hr = int(min(max(math.floor(hor), 0), R))
        if hr <= 0: return
        rows = np.arange(hr)[:, None] + 0.5
        el = np.arctan((hor - rows) / FY)
        ang = s.yaw + np.arctan(s.camx * TF); A = ang[None, :]
        gl, col = s.gl, s.col
        subg, subc = gl[:hr], col[:hr]
        h = hsh(np.floor(A * 150).astype(np.int64), np.floor(el * 150).astype(np.int64), 5)
        star = h > 0.991
        tw = (0.5 + 0.5 * np.sin(T * 2.5 + h * 400))
        subg[star] = np.where(h[star] > 0.996, ord('*'), np.where(h[star] > 0.99, ord('+'), ord('.')))
        subc[star] = (np.stack([0.7 + 0.3 * tw, 0.75 + 0.25 * tw, 0.9 + 0.1 * tw], -1)[star] * (0.5 + 0.5 * tw[star])[:, None])
        # clouds
        cl = np.sin(A * 4 + T * 0.03 + np.sin(el * 14) * 1.5) * np.sin(A * 9 - T * 0.02 + el * 11)
        cm = (cl > 0.5) & (el < 0.6) & (el > 0.02) & (subg == 32)
        subg[cm] = ord(':'); subc[cm] = np.array([0.17, 0.19, 0.32], np.float32)
        # moon
        MAZ, MEL = -0.55, 0.32
        dxm = ((A - MAZ + math.pi) % (2 * math.pi) - math.pi) * np.cos(el); dym = el - MEL
        r2 = dxm ** 2 + dym ** 2
        disc = r2 < 0.055 ** 2
        crescent = disc & (((dxm - 0.03) ** 2 + (dym - 0.008) ** 2) >= 0.05 ** 2)
        hal = np.exp(-r2 / (2 * 0.09 ** 2))
        hm = (hal > 0.18) & ~crescent
        subg[hm] = np.where(hal[hm] > 0.5, ord(':'), ord('.'))
        subc[hm] = np.array([0.55, 0.62, 0.95], np.float32) * (hal[hm] * 0.9)[:, None]
        subg[crescent] = ord('@'); subc[crescent] = np.array([1.0, 0.96, 0.78], np.float32)
        # aeroplane
        pa = 1.0 + 0.045 * T
        dang = (pa - s.yaw + math.pi) % (2 * math.pi) - math.pi
        if abs(dang) < FOV / 2 * 0.95:
            cc = int(s.C / 2 * (1 + math.tan(dang) / TF)); rr = int(hor - 0.5 * s.FY * 0.9)
            if 0 <= cc < C and 0 <= rr < hr:
                blink = int(T * 2) % 2
                for i in range(1, 7):
                    if 0 <= cc - i < C: gl[rr, cc - i] = ord('-'); col[rr, cc - i] = (0.2 / i + 0.1, 0.2 / i + 0.1, 0.25 / i + 0.1)
                gl[rr, cc] = ord('+'); col[rr:rr + 2, cc:cc + 2] = (1.5, 0.2, 0.1) if blink else (1.5, 1.5, 1.5)

    def make_bg(s, hor):
        R, C = s.R, s.C
        rr = np.arange(R)[:, None] + 0.5
        t = np.clip((hor - rr) / (0.7 * R), 0, 1)
        top = np.array([0.015, 0.03, 0.13]); hz = np.array([0.30, 0.22, 0.42])
        bgc = hz[None, :] * (1 - t) + top[None, :] * t
        bgc = np.where(rr < hor, bgc, np.array([0.06, 0.06, 0.10])[None, :])
        s.bg = np.broadcast_to(bgc[:, None, :], (R, C, 3)).astype(np.float32).copy()

    def floor_pass(s, hor, rdx, rdy):
        C, R, FY, w, T = s.C, s.R, s.FY, s.world, s.T
        r0 = max(int(math.floor(hor)), 0)
        if r0 >= R: return
        rows = np.arange(r0, R); dr = rows + 0.5 - hor
        ok = dr > 0.3; rows, dr = rows[ok], dr[ok]
        if rows.size == 0: return
        dd = (EYE * FY / dr)[:, None]
        wx = s.px + rdx[None, :] * dd; wy = s.py + rdy[None, :] * dd
        xt = np.mod(wx, P); yt = np.mod(wy, P)
        ix = np.clip(np.floor(wx).astype(np.int32), 0, N - 1); iy = np.clip(np.floor(wy).astype(np.int32), 0, N - 1)
        rx = (xt >= 1) & (xt < 5); ry = (yt >= 1) & (yt < 5)
        road = rx | ry
        sx_ = (xt < 1) | ((xt >= 5) & (xt < 6)); sy_ = (yt < 1) | ((yt >= 5) & (yt < 6))
        sidew = ~road & (sx_ | sy_)
        nz = hsh(np.floor(wx * 5), np.floor(wy * 5), 11)
        albedo = np.empty(wx.shape + (3,), np.float32); albedo[:] = (0.13, 0.13, 0.18)
        # park / plaza / sidewalk snow
        albedo[sidew] = (np.array([0.40, 0.43, 0.54], np.float32) * (0.85 + 0.3 * nz[sidew])[:, None])
        blk = ~road & ~sidew
        pk = w.park[iy, ix] & blk; pz = w.plaza[iy, ix] & blk
        albedo[pk] = (np.array([0.36, 0.48, 0.44], np.float32) * (0.85 + 0.3 * nz[pk])[:, None])
        chk = ((np.floor(wx) + np.floor(wy)) % 2) == 0
        albedo[pz & chk] = (0.55, 0.14, 0.14); albedo[pz & ~chk] = (0.52, 0.5, 0.45)
        # road markings
        nzy = ~sy_; nzx = ~sx_
        cl = (rx & nzy & (np.abs(xt - 3.0) < 0.07)) | (ry & nzx & (np.abs(yt - 3.0) < 0.07))
        albedo[cl] = (0.9, 0.7, 0.1)
        dash = (rx & nzy & ((np.abs(xt - 2.0) < 0.04) | (np.abs(xt - 4.0) < 0.04)) & (np.mod(wy * 0.5, 1) < 0.55)) | \
               (ry & nzx & ((np.abs(yt - 2.0) < 0.04) | (np.abs(yt - 4.0) < 0.04)) & (np.mod(wx * 0.5, 1) < 0.55))
        albedo[dash] = (0.55, 0.55, 0.6)
        zeb = (rx & sy_ & (np.mod(yt * 3, 1) < 0.55)) | (ry & sx_ & (np.mod(xt * 3, 1) < 0.55))
        albedo[zeb] = (0.62, 0.62, 0.66)
        # lamp pools
        dxA = np.minimum(np.abs(xt - 0.5), np.abs(xt - 5.5)); dyA = np.mod(yt - 6.0, 3.0) - 1.5
        poolA = np.exp(-(dxA ** 2 + dyA ** 2) / 0.8) * (yt >= 6)
        dyB = np.minimum(np.abs(yt - 0.5), np.abs(yt - 5.5)); dxB = np.mod(xt - 6.0, 3.0) - 1.5
        poolB = np.exp(-(dyB ** 2 + dxB ** 2) / 0.8) * (xt >= 6)
        pool = np.maximum(poolA, poolB)
        # shop glow spilling onto the pavement
        prox = np.maximum(np.where(xt < 1, 1 - xt, np.where((xt >= 5) & (xt < 6), xt - 5, 0)) * sx_,
                          np.where(yt < 1, 1 - yt, np.where((yt >= 5) & (yt < 6), yt - 5, 0)) * sy_) * sidew
        spill = prox * (0.6 + 0.4 * np.sin(wx * 2.1 + wy * 1.7 + T)) * 0.55
        light = 0.55 + 1.3 * pool[..., None] * WARM + spill[..., None] * np.array([1.0, 0.8, 0.5], np.float32)
        rgb = albedo * light * 1.55
        # wet-road shimmer of lights
        rgb[road] += (pool[road] * 0.25 * (0.6 + 0.4 * np.sin(wx[road] * 3 + T * 2)))[:, None] * np.array([1, .6, .3], np.float32)
        f = np.exp(-dd / FOGD)
        rgb = rgb * f[..., None] + FOGC * (1 - f)[..., None]
        s.col[rows[0]:rows[-1] + 1] = rgb

    def shade_wall(s, sty, lot, u, z, d, xface, htop, u0, T):
        n = len(u)
        fu2 = u * 2.0; wi = np.floor(fu2); fu = fu2 - wi
        fz2 = z / 0.9; fi = np.floor(fz2); fz = fz2 - fi
        hs = hsh(wi, fi, lot); hl = hsh(lot, 7, 3)
        glass = sty == 0
        litp = np.where(glass, 0.5, np.where(sty == 4, 0.8, 0.4))
        lit = hs < litp + 0.08 * np.sin(T * 0.04 + hs * 40)
        pane = np.where(glass, (fu > 0.05) & (fu < 0.95) & (fz > 0.1) & (fz < 0.9),
                        (fu > 0.2) & (fu < 0.8) & (fz > 0.22) & (fz < 0.78))
        pal = np.array([[0.05, 0.11, 0.18], [0.30, 0.15, 0.11], [0.30, 0.31, 0.35], [0.36, 0.30, 0.22], [0.33, 0.20, 0.14]], np.float32)
        base = pal[sty] * (0.8 + 0.4 * hl)[:, None]
        tex = (0.82 + 0.36 * hsh(np.floor(u * 8), np.floor(z * 8), lot))[:, None]
        sheen = 0.5 + 0.5 * np.sin(u * 0.35 + z * 0.22 + T * 0.4 + hl * 6)
        gbase = np.array([0.08, 0.20, 0.32], np.float32) * (0.7 + 1.1 * sheen)[:, None]
        dif = np.where(glass[:, None], gbase * 0.7, base * tex)
        dif = np.where(pane[:, None], np.where(glass[:, None], gbase * 1.15, base * 0.25), dif)
        emi = np.zeros((n, 3), np.float32)
        warm = np.array([1.0, 0.82, 0.5], np.float32); cool = np.array([0.7, 0.9, 1.0], np.float32)
        wc = np.where((hs > 0.5)[:, None], warm, cool) * (0.55 + 0.6 * hs)[:, None]
        lm = (pane & lit)[:, None]
        emi = np.where(lm, wc, emi)
        # ground-floor shopfronts with awnings and string lights
        sf = z < 0.55
        if sf.any():
            ui = np.floor(u); pf = u - ui
            spal = np.array([[1.0, 0.75, 0.4], [1.0, 0.4, 0.6], [0.4, 0.9, 0.95], [1.0, 1.0, 0.85]], np.float32)
            sc = spal[(hsh(np.floor(u * 0.5), lot, 9) * 4).astype(int) % 4]
            sp = sf & (pf > 0.08) & (pf < 0.92) & (z > 0.06)
            emi = np.where(sp[:, None], sc * (0.75 + 0.25 * np.sin(T * 1.3 + ui))[:, None], emi)
            dif = np.where((sf & ~sp)[:, None], dif * 0.5, dif)
        aw = (z >= 0.55) & (z < 0.62)
        if aw.any():
            red = (np.floor(u * 3) % 2 == 0)[:, None]
            dif = np.where(aw[:, None], np.where(red, np.array([0.7, 0.1, 0.1], np.float32), np.array([0.85, 0.85, 0.8], np.float32)), dif)
        ls = (z >= 0.66) & (z < 0.78) & (np.mod(u * 3, 1) < 0.4)
        if ls.any():
            cyc = ((np.floor(u * 3) + int(T * 2)) % 4).astype(int)
            lpal = np.array([[1, .1, .1], [.1, 1, .2], [1, .85, .2], [.9, .9, 1.0]], np.float32)
            emi = np.where(ls[:, None], lpal[cyc], emi)
        # rooftop Christmas lights on some buildings
        rl = (z > htop - 0.22) & (hl < 0.5) & (np.mod(u * 3, 1) < 0.45)
        if rl.any():
            cyc = ((np.floor(u * 3) + int(T * 3)) % 3).astype(int)
            lpal = np.array([[1, .1, .1], [.1, 1, .2], [.95, .95, 1.0]], np.float32)
            emi = np.where(rl[:, None], lpal[cyc], emi)
        # HOTEL sign
        hot = (sty == 4) & (z > 5.0) & (z < 8.2)
        if hot.any():
            hi = np.nonzero(hot)[0]
            px_ = 0.4
            urel = u[hi] - u0[hi] - (BLK - 29 * px_) / 2
            k = np.floor(urel / px_).astype(int); row = np.floor((8.0 - z[hi]) / px_).astype(int)
            inside = (k >= 0) & (k < 29) & (row >= 0) & (row < 7)
            letter = np.clip(k // 6, 0, 4); pxl = np.clip(k % 6, 0, 5)
            on = inside & (pxl < 5) & FONT[letter, np.clip(row, 0, 6), np.clip(pxl, 0, 4)]
            pulse = 0.75 + 0.25 * math.sin(T * 2.2)
            dif[hi] = (0.10, 0.02, 0.02)
            emi[hi] = np.where(on[:, None], np.array([1.0, 0.25, 0.3], np.float32) * pulse, 0.0)
        # lighting
        amb = np.where(xface, 0.62, 0.85)[:, None] * np.array([0.38, 0.42, 0.62], np.float32)
        lamp = (0.60 * np.exp(-z / 1.7) * (0.5 + 0.5 * np.cos(u * 2.0944)))[:, None] * WARM
        rgb = dif * (amb + lamp) * 2.5 + emi
        f = np.exp(-d / FOGD)[:, None]
        rgb = rgb * f + FOGC * (1 - f)
        return rgb

    def walls(s, hor, rdx, rdy):
        C, R, FY, w = s.C, s.R, s.FY, s.world
        px, py = s.px, s.py
        mapx = np.full(C, int(math.floor(px)), np.int64); mapy = np.full(C, int(math.floor(py)), np.int64)
        ax = np.where(np.abs(rdx) < 1e-9, 1e-9, rdx); ay = np.where(np.abs(rdy) < 1e-9, 1e-9, rdy)
        ddx = np.abs(1 / ax); ddy = np.abs(1 / ay)
        stx = np.where(ax > 0, 1, -1); sty_ = np.where(ay > 0, 1, -1)
        sdx = np.where(ax > 0, (mapx + 1 - px) * ddx, (px - mapx) * ddx)
        sdy = np.where(ay > 0, (mapy + 1 - py) * ddy, (py - mapy) * ddy)
        ymin = np.full(C, float(R)); act = np.ones(C, bool)
        rows_c = (np.arange(R) + 0.5)[:, None]
        zb = s.zb
        hx0, hy0 = (w.hotel[0], w.hotel[1])
        for _ in range(int(MAXD * 2.6)):
            m = sdx < sdy
            t = np.where(m, sdx, sdy)
            sdx = np.where(m, sdx + ddx, sdx); sdy = np.where(m, sdy, sdy + ddy)
            mapx = mapx + np.where(m, stx, 0); mapy = mapy + np.where(m, 0, sty_)
            ix = np.clip(mapx + 1, 0, N + 1); iy = np.clip(mapy + 1, 0, N + 1)
            h = w.Hp[iy, ix]
            oob = (ix == 0) | (ix == N + 1) | (iy == 0) | (iy == N + 1)
            hit = act & (h > 0)
            if hit.any():
                idx = np.nonzero(hit)[0]
                d = np.maximum(t[idx], 0.02); hh = h[idx]
                top = hor - (hh - EYE) / d * FY; bot = hor + EYE / d * FY
                lim = np.minimum(bot, ymin[idx])
                zb[idx] = np.minimum(zb[idx], d)
                mask = (rows_c >= top[None, :]) & (rows_c < lim[None, :])
                rr, jj = np.nonzero(mask)
                if rr.size:
                    cidx = idx[jj]
                    z = EYE + (hor - (rr + 0.5)) / FY * d[jj]
                    hxw = px + rdx[idx] * d; hyw = py + rdy[idx] * d
                    xf = m[idx]
                    u = np.where(xf, hyw, hxw)
                    u0 = np.where(xf, hy0, hx0).astype(np.float32)
                    cl = iy[idx], ix[idx]
                    sty = w.STYp[cl][jj]; lot = w.LOTp[cl][jj]
                    rgb = s.shade_wall(sty, lot, u[jj], z, d[jj], xf[jj], hh[jj], u0[jj], s.T)
                    s.col[rr, cidx] = rgb
                ymin[idx] = np.minimum(ymin[idx], top)
                act[idx] &= ymin[idx] > 0.5
            act &= ~oob & (t < MAXD)
            if not act.any(): break

    # -------------------------------------------------------------- sprites
    def put(s, c0, c1, r0, r1, color, d):
        if s.rects is not None:
            s.rects.append((c0, c1, r0, r1, float(color[0]), float(color[1]), float(color[2]), d)); return
        C, R = s.C, s.R
        c0 = int(c0); c1 = int(c1); r0 = int(r0); r1 = int(r1)
        if c1 <= 0 or c0 >= C or r1 <= 0 or r0 >= R or c1 <= c0 or r1 <= r0: return
        c0 = max(c0, 0); c1 = min(c1, C); r0 = max(r0, 0); r1 = min(r1, R)
        seg = s.zb[c0:c1] > d
        if not seg.any(): return
        f = math.exp(-d / FOGD)
        colr = np.asarray(color, np.float32) * f + FOGC * (1 - f)
        if seg.all(): s.col[r0:r1, c0:c1] = colr
        else:
            cc = s.col[r0:r1, c0:c1]; cc[:, seg] = colr

    def put_rows(s, c0, c1, r0, r1, cols, d):
        if s.rects is not None:
            for i in range(int(r1) - int(r0)):
                cc = cols[i]; s.rects.append((c0, c1, int(r0) + i, int(r0) + i + 1, float(cc[0]), float(cc[1]), float(cc[2]), d))
            return
        C, R = s.C, s.R
        c0 = int(c0); c1 = int(c1); r0 = int(r0); r1 = int(r1)
        a = max(r0, 0); b = min(r1, R); x0 = max(c0, 0); x1 = min(c1, C)
        if x1 <= x0 or b <= a or s.zb[x0:x1].min() <= d: return
        f = math.exp(-d / FOGD)
        cc = cols[a - r0:b - r0] * f + FOGC * (1 - f)
        s.col[a:b, x0:x1] = cc[:, None, :]

    def sprites(s, hor, T):
        C, FY, hf = s.C, s.FY, s.hf
        fx, fy = math.cos(s.yaw), math.sin(s.yaw)
        plx, ply = -fy * TF, fx * TF
        inv = 1.0 / (plx * fy - fx * ply)
        w = s.world

        def proj(xs, ys):
            dx = xs - s.px; dy = ys - s.py
            return inv * (fy * dx - fx * dy), inv * (-ply * dx + plx * dy)

        items = []

        def cull(xs, ys, maxd):
            tx, ty = proj(xs, ys)
            ok = (ty > 0.25) & (ty < maxd) & (np.abs(tx) < ty * 1.25 + 0.6)
            idx = np.nonzero(ok)[0]
            return idx, tx[idx], ty[idx]

        # lamps
        idx, tx, ty = cull(w.lamps[:, 0], w.lamps[:, 1], 28)
        for i, a, b in zip(idx, tx, ty): items.append((b, 0, a))
        idx, tx, ty = cull(w.trees[:, 0], w.trees[:, 1], 24)
        for i, a, b in zip(idx, tx, ty): items.append((b, 1, a, w.trees[i, 2], int(i)))
        idx, tx, ty = cull(w.sigs[:, 0], w.sigs[:, 1], 40)
        for i, a, b in zip(idx, tx, ty): items.append((b, 2, a, int(w.sigs[i, 2]), int(w.sigs[i, 3])))
        # big tree
        bx, by = w.big_tree
        a, b = proj(np.array([bx]), np.array([by]))
        if 0.3 < b[0] < 70 and abs(a[0]) < b[0] * 1.4 + 3: items.append((b[0], 3, a[0]))
        # vehicles
        cars = s.traffic.cars
        cx = np.array([c.x for c in cars]); cy = np.array([c.y for c in cars])
        idx, tx, ty = cull(cx, cy, 50)
        for i, a, b in zip(idx, tx, ty): items.append((b, 4, a, cars[i]))
        peds = s.traffic.peds
        pxs = np.array([p.x for p in peds]); pys = np.array([p.y for p in peds])
        idx, tx, ty = cull(pxs, pys, 32)
        for i, a, b in zip(idx, tx, ty): items.append((b, 5, a, peds[i]))
        items.sort(key=lambda it: -it[0])
        half = C / 2
        if s.fast: s.rects = []
        for it in items:
            d, kind, tx = it[0], it[1], it[2]
            c = int(half * (1 + tx / d))
            rb = hor + EYE / d * FY
            rz = (lambda z, d=d: hor - (z - EYE) / d * FY)
            if kind == 0: s.draw_lamp(c, d, rb, rz, T)
            elif kind == 1: s.draw_tree(c, d, rb, rz, T, it[3], it[4], False)
            elif kind == 2: s.draw_signal(c, d, rb, rz, T, it[3], it[4])
            elif kind == 3: s.draw_tree(c, d, rb, rz, T, 5.0, 999, True)
            elif kind == 4: s.draw_car(it[3], d, tx, c, rb, hor, rz, fx, fy)
            else: s.draw_ped(it[3], d, tx, c, rb, hor, rz, fx, fy, T)
        if s.fast:
            rl = s.rects; s.rects = None
            if rl:
                fastcore.k_rects(s.col, s.zb, s.fl, np.array(rl, np.float64), len(rl), FOGD, float(FOGC[0]), float(FOGC[1]), float(FOGC[2]))

    LPAL = np.array([(1, .15, .1), (.2, 1, .3), (1, .85, .3), (.9, .9, 1.0)], np.float32)

    def draw_lamp(s, c, d, rb, rz, T):
        hf = s.hf
        pw = max(1, int(0.02 * hf / d)); r0 = int(rz(1.3)); r1 = int(rb)
        if r1 - r0 < 2: return
        x0 = c - pw // 2
        if d < 18:
            rows = np.arange(r0, r1)
            s.put_rows(x0, x0 + pw, r0, r1, s.LPAL[((rows // 2) + int(T * 3)) % 4] * 0.9, d)
        else:
            s.put(x0, x0 + pw, r0, r1, (0.4, 0.4, 0.46), d)
        br = max(1, int(0.07 * hf / d))
        s.put(c - br, c + br + 1, r0 - br, r0 + br + 1, (1.3, 1.1, 0.7), d)

    def draw_tree(s, c, d, rb, rz, T, ht, idx, big):
        hf = s.hf
        r0 = int(rz(ht)); r1 = int(rb); n = r1 - r0
        if n < 2: return
        wmax = ht * (0.5 if big else 0.62) * hf / d / 2
        pal = np.array([(1.2, .1, .1), (1.2, .95, .2), (1.0, 1.0, 1.1), (.3, .55, 1.3)], np.float32)
        tw = max(1, int(wmax * 0.12))
        s.put(c - tw, c + tw + 1, r1 - max(1, n // 9), r1, (0.28, 0.17, 0.08), d)
        step = max(1, n // 14)
        for j in range(n):
            fr = j / n; tier = (fr * 4) % 1.0
            hw = max(0, int(wmax * (0.30 + 0.70 * tier) * (0.45 + 0.55 * fr)))
            g = 0.75 + 0.45 * tier
            s.put(c - hw, c + hw + 1, r0 + j, r0 + j + 1, (0.05 * g, 0.34 * g, 0.12 * g), d)
            if j % step == 0 and hw > 1:
                for q in range(1 + hw // 6):
                    pos = c - hw + int(hsh(idx, j * 7 + q, int(T * 1.5)) * (2 * hw + 1))
                    cc = pal[int(hsh(idx, j, q + 4) * 4)]
                    sz = 1 if d > 12 else 2
                    s.put(pos, pos + sz, r0 + j, r0 + j + sz, cc, d)
        sr = max(1, int(0.12 * hf / d)) if big else 1
        pulse = 0.8 + 0.4 * math.sin(T * 3)
        s.put(c - sr, c + sr + 1, r0 - 2 * sr, r0 + 1, (1.4 * pulse, 1.2 * pulse, 0.4), d)

    def draw_signal(s, c, d, rb, rz, T, kx, ky):
        hf = s.hf
        pw = max(1, int(0.025 * hf / d)); r0 = int(rz(0.95)); r1 = int(rb)
        lr = max(1, int(0.045 * hf / d))
        s.put(c - pw // 2, c - pw // 2 + pw, r0, r1, (0.30, 0.30, 0.34), d)
        s.put(c - lr - 1, c + lr + 2, r0 - 1, r0 + 4 * lr + 2, (0.04, 0.04, 0.05), d)
        lh = light_H(kx, ky, T); lv = light_V(kx, ky, T)
        lc = [(0.2, 1.4, 0.3), (1.4, 0.9, 0.1), (1.5, 0.15, 0.1)]
        s.put(c - lr // 2, c - lr // 2 + lr + 1, r0 + 1, r0 + 1 + lr + 1, lc[lh], d)
        s.put(c - lr // 2, c - lr // 2 + lr + 1, r0 + 2 * lr + 1, r0 + 3 * lr + 2, lc[lv], d)

    def draw_car(s, v, d, tx, c, rb, hor, rz, fx, fy):
        hf = s.hf
        hxd, hyd = (v.dir, 0.0) if v.ax == 0 else (0.0, v.dir)
        al_r = -hxd * fy + hyd * fx
        al_f = hxd * fx + hyd * fy
        wid = v.L * abs(al_r) + v.W * abs(al_f)
        hw = max(1, int(0.5 * hf * wid / d))
        rg = int(rb); rw = int(rz(0.08)); rbod = int(rz(v.Ht * 0.62)); rtop = int(rz(v.Ht))
        if rw <= rbod: rbod = rw - 1
        if rbod <= rtop: rtop = rbod - 1
        s.put(c - hw - 1, c + hw + 2, rg - 1, rg + 1, (0.02, 0.02, 0.04), d)           # shadow
        shade = 0.75 + 0.25 * abs(al_f)
        body = tuple(min(1.1, x * shade * 1.5 + 0.10) for x in v.col)
        light = tuple(min(1.3, x * 1.35 + 0.08) for x in body)
        glass = (0.30, 0.50, 0.85)
        if v.kind == "bus":
            s.put(c - hw, c + hw + 1, rtop, rw, body, d)
            wr0 = rtop + max(1, (rw - rtop) // 6); wr1 = wr0 + max(1, (rw - rtop) // 3)
            s.put(c - hw + 1, c + hw, wr0, wr1, (1.1, 0.9, 0.55), d)
            if hw > 8 and abs(al_r) > 0.5:
                for x in range(c - hw + 3, c + hw - 2, max(3, hw // 6)): s.put(x, x + 1, wr0, wr1, body, d)
            s.put(c - hw, c + hw + 1, rtop, rtop + 1, light, d)
        else:
            s.put(c - hw, c + hw + 1, rbod, rw, body, d)
            s.put(c - hw, c + hw + 1, rbod, rbod + 1, light, d)
            cab = max(1, int(hw * (0.58 if v.kind != "van" else 0.85)))
            s.put(c - cab, c + cab + 1, rtop, rbod, glass, d)
            s.put(c - cab, c + cab + 1, rtop, rtop + 1, body, d)
            if v.kind == "taxi":
                tw = max(1, cab // 2)
                s.put(c - tw, c + tw + 1, rtop - 2, rtop, (1.4, 1.3, 0.4), d)
        # wheels
        if abs(al_r) > 0.45 and hw > 3:
            wr = max(1, rg - rw + 1)
            for sg in (-1, 1):
                x = c + int(sg * hw * 0.62)
                s.put(x - wr, x + wr + 1, rw - 1, rg, (0.03, 0.03, 0.04), d)
        # lights
        lr = max(1, int(0.045 * hf / d)); rl = (rbod + rw) // 2
        if abs(al_f) > 0.6:
            colr = (1.5, 1.4, 1.1) if al_f < 0 else (1.5, 0.15, 0.08)
            for sg in (-1, 1):
                x = c + int(sg * hw * 0.72)
                s.put(x - lr, x + lr + 1, rl, rl + lr + 1, colr, d)
        else:
            sgn = 1 if al_r > 0 else -1
            xf = c + sgn * max(0, hw - lr - 1); xr = c - sgn * max(0, hw - lr - 1)
            s.put(xf - lr, xf + lr + 1, rl, rl + lr + 1, (1.5, 1.4, 1.1), d)
            s.put(xr - lr, xr + lr + 1, rl, rl + lr + 1, (1.5, 0.15, 0.08), d)

    SKIN = [(0.95, 0.76, 0.62), (0.78, 0.56, 0.42), (0.55, 0.37, 0.26), (0.38, 0.25, 0.18)]
    TROUS = [(0.12, 0.13, 0.22), (0.18, 0.14, 0.12), (0.10, 0.10, 0.12), (0.25, 0.28, 0.40)]

    def draw_ped(s, p, d, tx, c, rb, hor, rz, fx, fy, T):
        hf = s.hf
        hw = max(1, int(0.075 * hf / d))
        for i in range(p.n):
            off = p.offs[i]
            ox, oy = (0.0, off) if p.o == 0 else (off, 0.0)
            cc = c + int(hf * (-ox * fy + oy * fx) / d)
            rh = int(rz(0.46)); rn = int(rz(0.375)); rt = int(rz(0.19)); rg = int(rb)
            coat = tuple(min(1.2, x * 1.25) for x in p.cols[i])
            skin = s.SKIN[(i + int(p.ph * 10)) % 4]; tr = s.TROUS[int(p.ph * 7) % 4]
            s.put(cc - hw - 1, cc + hw + 2, rg - 1, rg + 1, (0.02, 0.02, 0.04), d)       # shadow
            if rg - rh < 4:
                s.put(cc, cc + hw, rh, rn, skin, d); s.put(cc - hw // 2, cc + hw + 1 - hw // 2, rn, rt, coat, d); s.put(cc, cc + max(1, hw), rt, rg, tr, d)
                continue
            st = int(math.sin(T * 6 + p.ph + i) * max(1, hw) * 0.7)
            lw = max(1, (hw * 2 + 1) // 2 - 0)
            s.put(cc - hw + st, cc - hw + st + lw, rt, rg, tr, d)
            s.put(cc + hw + 1 - lw - st, cc + hw + 1 - st, rt, rg, tr, d)
            s.put(cc - hw, cc + hw + 1, rn, rt + 1, coat, d)                              # torso
            arm = tuple(x * 0.8 for x in coat)
            s.put(cc - hw - 1, cc - hw, rn + 1, rt, arm, d); s.put(cc + hw + 1, cc + hw + 2, rn + 1, rt, arm, d)
            hh = max(1, int(hw * 0.8))
            s.put(cc - hh, cc + hh + 1, rh, rn, skin, d)                                  # head
            if p.hat[i]:
                s.put(cc - hh, cc + hh + 1, rh - max(1, (rn - rh) // 2), rh + 1, (1.3, 0.1, 0.1), d)
                s.put(cc, cc + 1, rh - max(1, (rn - rh) // 2) - 1, rh - max(1, (rn - rh) // 2), (1.3, 1.3, 1.3), d)
            if p.bag[i]:
                s.put(cc + hw + 2, cc + hw + 2 + max(1, hw), rn + (rt - rn) // 2, rt + 1, (1.1, 0.25, 0.6), d)

    def snow_pass(s, hor, dt, T):
        sn = s.snow
        sn[:, 2] -= 0.9 * dt
        sn[:, 0] += 0.25 * dt * np.sin(T + sn[:, 1]); 
        low = sn[:, 2] < 0
        sn[low, 2] += 7.0
        # world coordinates relative to the player, wrapped in a box that follows the player
        rel = sn[:, :2].copy()
        sn[:, 0] = (sn[:, 0] - (s.px - s.lastpx) + 14) % 28 - 14
        sn[:, 1] = (sn[:, 1] - (s.py - s.lastpy) + 14) % 28 - 14
        fx, fy = math.cos(s.yaw), math.sin(s.yaw)
        plx, ply = -fy * TF, fx * TF
        inv = 1.0 / (plx * fy - fx * ply)
        dx, dy = sn[:, 0], sn[:, 1]
        tx = inv * (fy * dx - fx * dy); ty = inv * (-ply * dx + plx * dy)
        ok = (ty > 0.4) & (np.abs(tx) < ty * 1.05)
        c = (s.C / 2 * (1 + tx[ok] / ty[ok])).astype(int)
        r = (hor - (sn[ok, 2] - EYE) / ty[ok] * s.FY).astype(int)
        v = (c >= 0) & (c < s.C) & (r >= 0) & (r < s.R)
        c, r, dd = c[v], r[v], ty[ok][v]
        vis = s.zb[c] > dd
        c, r, dd = c[vis], r[vis], dd[vis]
        s.col[r, c] = (1.3, 1.35, 1.5)
        nr = dd < 6
        r2, c2 = r[nr], np.minimum(c[nr] + 1, s.C - 1)
        s.col[r2, c2] = (1.1, 1.15, 1.3); s.col[np.minimum(r2 + 1, s.R - 1), c[nr]] = (1.1, 1.15, 1.3)

    # -------------------------------------------------------------- frame
    def render_scene(s, dt):
        T = s.T
        hor = s.R / 2 + s.pitch * s.FY
        s.gl = np.full((s.R, s.C), 32, np.uint8); s.col = np.zeros((s.R, s.C, 3), np.float32)
        s.zb = np.full(s.C, 1e9)
        fx, fy = math.cos(s.yaw), math.sin(s.yaw)
        rdx = fx + (-fy * TF) * s.camx; rdy = fy + (fx * TF) * s.camx
        s.make_bg(hor); s.col[:] = s.bg
        s.sky(T, hor)
        if s.fast:
            w = s.world
            s.fl[:] = False; s.refl[:] = 0
            r0 = max(int(math.floor(hor)), 0)
            if r0 < s.R:
                fastcore.k_floor(s.col, s.refl, s.fl, s.px, s.py, rdx, rdy, hor, s.FY, T, w.park, w.plaza, FOGD, float(FOGC[0]), float(FOGC[1]), float(FOGC[2]), r0)
            fastcore.k_walls(s.col, s.zb, s.fl, s.px, s.py, rdx, rdy, hor, s.FY, T, w.Hp, w.STYp, w.LOTp, float(w.hotel[0]), float(w.hotel[1]), FONT,
                             MAXD, FOGD, float(FOGC[0]), float(FOGC[1]), float(FOGC[2]))
            s.sprites(hor, T)
            s.snow_pass(hor, dt, T)
            fastcore.k_reflect(s.col, s.refl, s.fl, hor, T)
        else:
            s.floor_pass(hor, rdx, rdy)
            s.walls(hor, rdx, rdy)
            s.sprites(hor, T)
            s.snow_pass(hor, dt, T)
        s.lastpx, s.lastpy = s.px, s.py

    def blit_frame(s):
        pg, scr = s.pg, s.screen
        col = np.clip(s.col, 0, 1.8)
        img = np.clip(col / (1.0 + 0.15 * col), 0, 1) ** 0.58           # bright, clear exposure
        blur = (img * 4 + np.roll(img, 1, 0) + np.roll(img, -1, 0) + np.roll(img, 1, 1) + np.roll(img, -1, 1)) / 8.0
        img = np.clip(img + 0.7 * (img - blur), 0, 1)                    # crisp edges
        gray = img.mean(axis=2, keepdims=True)
        img = np.clip(gray + (img - gray) * 1.25, 0, 1)
        pg.surfarray.blit_array(s.small, np.ascontiguousarray((img * 255).astype(np.uint8).transpose(1, 0, 2)))
        size = (s.C * s.cell, s.R * s.cell)
        big = pg.transform.scale(s.small, size)
        big.blit(s.mask, (0, 0), special_flags=pg.BLEND_RGB_MULT)
        scr.fill((0, 0, 0)); scr.blit(big, (s.ox, s.oy))
        if s.glow:
            g = np.clip(col - 0.9, 0, 1)
            pg.surfarray.blit_array(s.gsmall, np.ascontiguousarray((g * 160).astype(np.uint8).transpose(1, 0, 2)))
            sm = pg.transform.smoothscale(s.gsmall, (max(8, s.C // 8), max(6, s.R // 8)))
            scr.blit(pg.transform.smoothscale(sm, size), (s.ox, s.oy), special_flags=pg.BLEND_RGB_ADD)

    # -------------------------------------------------------------- HUD / map
    def text(s, msg, pos, font=None, color=(255, 240, 200), shadow=True):
        font = font or s.hud_font
        if shadow: s.screen.blit(font.render(msg, True, (0, 0, 0)), (pos[0] + 1, pos[1] + 1))
        s.screen.blit(font.render(msg, True, color), pos)

    def draw_hud(s, fps):
        pg = s.pg
        comp = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
        brg = (math.degrees(s.yaw) + 90) % 360
        loc = s.world.name_at(s.px, s.py)
        people = sum(p.n for p in s.traffic.peds)
        band = pg.Surface((s.W, int(s.hud_font.get_height() * 2.5)), pg.SRCALPHA); band.fill((0, 0, 0, 150))
        by = s.Hh - band.get_height()
        s.screen.blit(band, (0, by))
        s.text("night | %s | %s %03d\u00b0 | people: %d | cars: %d | snow: %d" % (loc, comp[int((brg + 22.5) // 45) % 8], brg, people, len(s.traffic.cars), len(s.snow)),
               (8, by + 3), s.hud_font, (150, 255, 170), False)
        s.text("city_v8.py \u2022 running \u2022 %d fps \u2022 %dx%d dots \u2022 %s \u2022 \u266a %s   (H = keys)" % (fps, s.C, s.R, "turbo" if s.fast else "compat", "on" if s.music_on else "off"),
               (8, by + 3 + s.hud_font.get_height() + 2), s.hud_font, (200, 205, 215), False)
        if s.help:
            lines = ["WASD / arrows  walk & turn     Mouse  look 360\u00b0     Shift  run     TAB  map     Click map  teleport",
                     "M music   + / -  volume   X mute   G glow   F full screen   P pause   Esc  free mouse (Esc again quits)"]
            for i, l in enumerate(lines): s.text(l, (14, by - 26 * (len(lines) - i)), s.hud_font, (255, 240, 200))
        if s.map_mode == 1: s.draw_minimap()

    def draw_minimap(s):
        pg = s.pg; half = 40; size = int(min(s.W, s.Hh) * 0.26)
        view = pg.Surface((half * 2, half * 2)); view.fill((5, 5, 12))
        view.blit(s.mapsurf, (-(int(s.px) - half), -(int(s.py) - half)))
        view = pg.transform.scale(view, (size, size))
        x0, y0 = s.W - size - 14, 14
        s.screen.blit(view, (x0, y0)); pg.draw.rect(s.screen, (255, 230, 150), (x0, y0, size, size), 2)
        cx, cy = x0 + size // 2, y0 + size // 2
        self_arrow(s.screen, cx, cy, s.yaw, size / (half * 2) * 6)

    def draw_bigmap(s):
        pg = s.pg
        s.screen.fill((6, 8, 16))
        sc = min((s.W - 40) / N, (s.Hh - 150) / N)
        sz = int(N * sc); x0 = (s.W - sz) // 2; y0 = 120
        s.map_rect = (x0, y0, sz, sz)
        s.screen.blit(pg.transform.scale(s.mapsurf, (sz, sz)), (x0, y0))
        pg.draw.rect(s.screen, (255, 230, 150), (x0 - 1, y0 - 1, sz + 2, sz + 2), 2)
        for k in range(NB):
            t = AVE[k]; cx = x0 + int((k * P + 3) * sc)
            img = s.map_font.render(t, True, (255, 230, 170)); img = pg.transform.rotate(img, 90)
            s.screen.blit(img, (cx - img.get_width() // 2, y0 - img.get_height() - 4))
        for k in range(NB):
            cy = y0 + int((k * P + 3) * sc)
            s.screen.blit(s.map_font.render(ST[k], True, (170, 210, 255)), (max(2, x0 - 4 - s.map_font.size(ST[k])[0]), cy - 6))
        for (lx, ly, name) in s.world.labels:
            if name == "Park": continue
            t = s.map_font.render(name, True, (255, 255, 255))
            px_, py_ = x0 + int(lx * sc), y0 + int(ly * sc)
            s.screen.blit(t, (px_ - t.get_width() - 3, py_ - 6) if name.startswith('Christ') else (px_ + 3, py_ - 6))
        self_arrow(s.screen, x0 + int(s.px * sc), y0 + int(s.py * sc), s.yaw, 12)
        s.text("CITY MAP  -  click anywhere to teleport  -  TAB to close      You: %s" % s.world.name_at(s.px, s.py), (14, 8))

    def teleport(s, mx, my):
        x0, y0, sz, _ = s.map_rect
        if not (x0 <= mx < x0 + sz and y0 <= my < y0 + sz): return
        wx = (mx - x0) / sz * N; wy = (my - y0) / sz * N
        for rad in range(0, 12):
            for dx in range(-rad, rad + 1):
                for dy in range(-rad, rad + 1):
                    if not s.world.blocked(wx + dx, wy + dy, 0.2):
                        s.px, s.py = wx + dx, wy + dy; return

    # -------------------------------------------------------------- main loop
    def move(s, dt, keys):
        pg = s.pg
        spd = (4.2 if keys[pg.K_LSHIFT] or keys[pg.K_RSHIFT] else 1.3) * dt
        fx, fy = math.cos(s.yaw), math.sin(s.yaw)
        mx = my = 0.0
        if keys[pg.K_w] or keys[pg.K_UP]: mx += fx; my += fy
        if keys[pg.K_s] or keys[pg.K_DOWN]: mx -= fx; my -= fy
        if keys[pg.K_d]: mx -= fy; my += fx
        if keys[pg.K_a]: mx += fy; my -= fx
        n = math.hypot(mx, my)
        if n > 0:
            mx, my = mx / n * spd, my / n * spd
            if not s.world.blocked(s.px + mx, s.py): s.px += mx
            if not s.world.blocked(s.px, s.py + my): s.py += my
        turn = (keys[pg.K_RIGHT] or keys[pg.K_e]) - (keys[pg.K_LEFT] or keys[pg.K_q])
        s.yaw += turn * 1.9 * dt
        if keys[pg.K_PAGEUP]: s.pitch = min(0.7, s.pitch + dt)
        if keys[pg.K_PAGEDOWN]: s.pitch = max(-0.7, s.pitch - dt)
        if not s.mouse_free and s.map_mode != 2:
            rx, ry = pg.mouse.get_rel()
            s.yaw += rx * 0.0032; s.pitch = min(0.7, max(-0.7, s.pitch - ry * 0.0030))

    def run(s):
        pg = s.pg; clock = pg.time.Clock(); frames = 0
        s.lastpx, s.lastpy = s.px, s.py
        fps = 60.0; running = True; t_bench = None
        if s.args.map: s.map_mode = 2
        if s.args.pos:
            s.px, s.py, s.yaw, s.pitch = s.args.pos
        while running:
            dt = min(clock.tick(60 if not s.args.bench else 0) / 1000.0, 0.05)
            if s.args.bench or s.args.shot: dt = 1 / 30
            for ev in pg.event.get():
                if ev.type == pg.QUIT: running = False
                elif ev.type == pg.VIDEORESIZE and not s.fullscreen:
                    s.screen = pg.display.set_mode(ev.size, pg.RESIZABLE); s.setup_screen()
                elif ev.type == pg.KEYDOWN:
                    k = ev.key
                    if k == pg.K_ESCAPE:
                        if s.map_mode == 2: s.map_mode = 1; s.grab(True)
                        elif s.mouse_free and time.time() - s.esc_t < 4: running = False
                        else: s.mouse_free = True; s.esc_t = time.time(); s.grab(False)
                    elif k == pg.K_TAB:
                        s.map_mode = (s.map_mode + 1) % 3
                        s.grab(s.map_mode != 2 and not s.mouse_free)
                    elif k == pg.K_m: s.toggle_music()
                    elif k in (pg.K_PLUS, pg.K_EQUALS, pg.K_KP_PLUS): s.set_volume(0.07)
                    elif k in (pg.K_MINUS, pg.K_KP_MINUS): s.set_volume(-0.07)
                    elif k == pg.K_x: s.toggle_mute()
                    elif k == pg.K_g: s.glow = not s.glow
                    elif k == pg.K_h: s.help = not s.help
                    elif k == pg.K_p: s.paused = not s.paused
                    elif k == pg.K_f:
                        pg.display.toggle_fullscreen(); s.fullscreen = not s.fullscreen
                        s.screen = pg.display.get_surface(); s.setup_screen()
                elif ev.type == pg.MOUSEBUTTONDOWN:
                    if s.map_mode == 2: s.teleport(*ev.pos)
                    elif s.mouse_free: s.mouse_free = False; s.grab(True)
            if not s.paused:
                s.move(dt, pg.key.get_pressed())
                s.T += dt
                s.traffic.update(dt, s.T, s.px, s.py)
            if s.map_mode == 2:
                s.draw_bigmap()
            else:
                s.render_scene(dt if not s.paused else 0.0)
                s.blit_frame()
                s.draw_hud(fps)
            pg.display.flip()
            fps = fps * 0.9 + (1.0 / max(clock.get_time() / 1000.0, 1e-3)) * 0.1 if clock.get_time() else fps
            frames += 1
            if s.auto and not s.args.bench and not s.args.shot and s.map_mode != 2 and not s.paused:
                s.acc_t = getattr(s, 'acc_t', 0.0) + clock.get_time() / 1000.0; s.acc_n = getattr(s, 'acc_n', 0) + 1
                if s.acc_t > 2.5:
                    afps = s.acc_n / s.acc_t; s.acc_t = 0.0; s.acc_n = 0
                    cur = min(range(len(s.presets)), key=lambda i: abs(s.presets[i] - s.args.cols))
                    top = len(s.presets) - 1 if s.fast else 2
                    if afps < 26 and cur > 0: s.args.cols = s.presets[cur - 1]; s.setup_screen()
                    elif afps > 70 and cur < top: s.args.cols = s.presets[cur + 1]; s.setup_screen()
            if s.args.bench:
                if frames == 10: t_bench = time.time()
                if frames == 10 + s.args.bench:
                    el = time.time() - t_bench
                    print("BENCH %d frames in %.2fs = %.1f fps  (grid %dx%d)" % (s.args.bench, el, s.args.bench / el, s.C, s.R)); running = False
            if s.args.shot and frames >= s.args.shot_after:
                pg.image.save(s.screen, s.args.shot); print("saved", s.args.shot); running = False
        pg.quit()


def self_arrow(surf, cx, cy, yaw, size):
    import pygame
    pts = [(cx + math.cos(yaw) * size, cy + math.sin(yaw) * size),
           (cx + math.cos(yaw + 2.5) * size * 0.8, cy + math.sin(yaw + 2.5) * size * 0.8),
           (cx + math.cos(yaw - 2.5) * size * 0.8, cy + math.sin(yaw - 2.5) * size * 0.8)]
    pygame.draw.polygon(surf, (255, 60, 60), pts); pygame.draw.polygon(surf, (255, 255, 255), pts, 2)
    a, b = yaw - FOV / 2, yaw + FOV / 2
    for ang in (a, b):
        pygame.draw.line(surf, (255, 255, 120), (cx, cy), (cx + math.cos(ang) * size * 3, cy + math.sin(ang) * size * 3), 1)


def main():
    ap = argparse.ArgumentParser(description="Christmas Night City 3D")
    ap.add_argument("--windowed", action="store_true", help="(default) normal window")
    ap.add_argument("--fullscreen", action="store_true", help="start full screen")
    ap.add_argument("--smooth", action="store_true", default=True, help=argparse.SUPPRESS)
    ap.add_argument("--size", default=None, help="window size, e.g. 1600x900 (implies --windowed)")
    ap.add_argument("--cols", type=int, default=0, help="dots across (e.g. 240, 360, 480). Default: automatic")
    ap.add_argument("--no-music", action="store_true")
    ap.add_argument("--no-glow", action="store_true")
    ap.add_argument("--glow", action="store_true", help="add a soft bloom")
    ap.add_argument("--no-turbo", action="store_true", help="use the slower NumPy renderer")
    ap.add_argument("--map", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--bench", type=int, default=0, help=argparse.SUPPRESS)
    ap.add_argument("--shot", default=None, help=argparse.SUPPRESS)
    ap.add_argument("--shot-after", type=int, default=45, dest="shot_after", help=argparse.SUPPRESS)
    ap.add_argument("--pos", type=float, nargs=4, default=None, help=argparse.SUPPRESS)
    args = ap.parse_args()
    args.cols_set = args.cols > 0
    if not args.cols_set: args.cols = 240
    try:
        App(args).run()
    except Exception:
        import traceback
        msg = traceback.format_exc()
        try: open(os.path.join(HERE, "city_error.log"), "w").write(msg)
        except Exception: pass
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, "The city stopped:\n\n" + msg[-900:], "Christmas Night City", 0x10)
        except Exception:
            print(msg)
        sys.exit(1)


if __name__ == "__main__":
    main()
