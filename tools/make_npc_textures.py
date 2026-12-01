"""Christmas NPC costumes for the North Pole workshop, drawn as villager profession overlays (64x64, vanilla VillagerModel UVs).

    Santa Claus     -> nitwit + villager type biomeswevegone:salem
    Mrs Claus       -> nitwit + villager type biomeswevegone:red_rock
    Elf             -> nitwit + villager type biomeswevegone:skyris   (the little workshop elves, scaled down with generic.scale)
    Head Elf Jingle -> wears the elf costume too (a bigger elf with a name tag); elf(head=True) is kept as a spare design

They keep the normal villager face from villager.png (skin, eyes, nose): the overlay leaves those pixels transparent
and only paints what each character adds (hats, hair, brows, beard, glasses, clothes). Every cloth colour is a small
palette of close shades with slightly shifted hues, shaded like the vanilla textures: lit from above, darker at the
edges and in fold lines, plus soft clumped variation (never random per-pixel speckle).

Run:  python -I make_npc_textures.py      -> writes the pack textures, rebuilds ATM10_North_Pole_Santa.zip, and writes
      preview_npcs.png (each character rendered front-on and at an angle with the real villager base/type textures)."""
import os, sys, zipfile, hashlib, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import png_io, villager_render

CLEAR = (0, 0, 0, 0)
BASE_TEX = os.path.join(HERE, "ref", "villager.png")          # vanilla villager.png (copied from the client jar)
SNOW_TEX = os.path.join(HERE, "ref", "snow.png")              # vanilla snow type overlay (preview only)
BASE = png_io.read(BASE_TEX)


# ------------------------------------------------------------------------------------------------ palettes (dark -> light)
def ramp(*cs): return [c + (255,) for c in cs]
RED = ramp((96, 12, 22), (124, 16, 26), (150, 22, 30), (172, 30, 34), (192, 40, 40), (210, 56, 50), (226, 80, 68))
RED_W = ramp((112, 22, 18), (140, 30, 22), (166, 40, 28), (188, 52, 34), (206, 66, 42))           # warmer (orange) reds
RED_C = ramp((104, 14, 34), (130, 20, 42), (154, 26, 48), (174, 32, 54), (192, 42, 60))           # cooler (crimson) reds
FUR = ramp((176, 182, 196), (198, 204, 214), (218, 222, 230), (232, 234, 238), (244, 244, 244), (252, 251, 248))
FUR_W = ramp((214, 208, 196), (230, 224, 212), (242, 238, 228), (250, 248, 240))
HAIR = ramp((150, 152, 162), (176, 178, 186), (200, 202, 208), (222, 222, 226), (238, 238, 240))
GREEN = ramp((18, 62, 30), (24, 82, 38), (32, 104, 46), (42, 124, 54), (56, 146, 64), (76, 166, 78))
GREEN_Y = ramp((34, 74, 22), (46, 96, 28), (58, 118, 34), (72, 138, 40))                          # yellower greens
GREEN_B = ramp((16, 64, 48), (22, 84, 60), (30, 104, 72), (40, 122, 84))                          # bluer greens
DGREEN = ramp((14, 44, 26), (20, 58, 32), (28, 72, 40), (36, 86, 48))
BLACK = ramp((16, 14, 16), (26, 22, 24), (38, 32, 34), (52, 46, 46), (68, 60, 60))
BROWN = ramp((52, 30, 18), (70, 42, 24), (88, 54, 30), (108, 68, 38))
GOLD = ramp((128, 84, 14), (170, 120, 26), (214, 164, 44), (240, 204, 84), (252, 236, 150))
WHITE_STRIPE = ramp((214, 214, 220), (232, 232, 236), (246, 246, 246))
APRON = ramp((206, 202, 196), (224, 222, 216), (240, 238, 232), (250, 249, 245))
HOLLY = ramp((20, 84, 36), (34, 116, 50))
BERRY = (206, 24, 34, 255)


def h2(x, y, s=0):
    n = (x * 374761393 + y * 668265263 + s * 2147483647) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.0


def tone(pal, t, x, y, var=0.10, seed=0, alts=()):
    """Shade index from light level t (0..1) + clumped 2x2 noise; occasionally use a hue-shifted sister palette."""
    n = h2(x // 2, y // 2, seed) * 0.65 + h2(x, y, seed + 7) * 0.35
    v = min(0.999, max(0.0, t + (n - 0.5) * 2 * var))
    if alts:
        r = h2(x // 2 + 31, y // 3 + 17, seed + 3)
        if r < 0.14: pal = alts[0]
        elif r < 0.24 and len(alts) > 1: pal = alts[1]
    return pal[int(v * len(pal))]


def box(u, v, w, h, d):
    return {"top": (u + d, v, u + d + w, v + d), "bottom": (u + d + w, v, u + d + 2 * w, v + d),
            "right": (u, v + d, u + d, v + d + h), "front": (u + d, v + d, u + d + w, v + d + h),
            "left": (u + d + w, v + d, u + 2 * d + w, v + d + h), "back": (u + 2 * d + w, v + d, u + 2 * d + 2 * w, v + d + h)}


HEAD, HAT, NOSE = box(0, 0, 8, 10, 8), box(32, 0, 8, 10, 8), box(24, 0, 2, 4, 2)
BODY, ROBE = box(16, 20, 8, 12, 6), box(0, 38, 8, 20, 6)
ARM, FORE, LEG = box(44, 22, 4, 8, 4), box(40, 38, 8, 4, 4), box(0, 22, 4, 12, 4)
SIDES = ("front", "right", "back", "left")


class Tex:
    def __init__(self, seed):
        self.img = [[CLEAR] * 64 for _ in range(64)]; self.seed = seed

    def px(self, x, y, c): self.img[y][x] = c if len(c) == 4 else c + (255,)

    def get(self, x, y): return self.img[y][x]

    def cloth(self, rect, pal, top=0.70, bottom=0.40, edge=0.12, folds=(), alts=(), var=0.10, rows=None):
        """Fill (part of) a face with shaded cloth. folds = columns (relative) that sit in a fold (darker)."""
        x0, y0, x1, y1 = rect
        ys = range(y0, y1) if rows is None else [y0 + r for r in rows if y0 + r < y1]
        for y in ys:
            ty = (y - y0) / max(1, (y1 - y0) - 1)
            for x in range(x0, x1):
                t = top + (bottom - top) * ty
                if x in (x0, x1 - 1): t -= edge
                if (x - x0) in folds: t -= 0.15
                if (x - x0 - 1) in folds: t += 0.06                       # the lit side of a fold
                self.px(x, y, tone(pal, t, x, y, var, self.seed, alts))

    def row(self, rect, r, pal, t=0.75, cols=None, var=0.06):
        x0, y0, x1, y1 = rect
        for x in range(x0, x1):
            if cols is None or (x - x0) in cols: self.px(x, y0 + r, tone(pal, t, x, y0 + r, var, self.seed))

    def col(self, rect, c, pal, t=0.75, rows=None, var=0.06):
        x0, y0, x1, y1 = rect
        for y in range(y0, y1):
            if rows is None or (y - y0) in rows: self.px(x0 + c, y, tone(pal, t - 0.25 * (y - y0) / max(1, y1 - y0), x0 + c, y, var, self.seed))

    def at(self, rect, pts, c):
        x0, y0 = rect[0], rect[1]
        for (x, y) in pts: self.px(x0 + x, y0 + y, c)

    def skin(self, x, y, tint=(0, 0, 0), dk=1.0):
        """The base villager skin at (x, y), optionally tinted (rosy cheeks/nose) - keeps vanilla's shading."""
        c = BASE[y][x]
        return (min(255, int(c[0] * dk) + tint[0]), max(0, min(255, int(c[1] * dk) + tint[1])), max(0, min(255, int(c[2] * dk) + tint[2])), 255)


# ------------------------------------------------------------------------------------------------ shared pieces
def red_suit_shades(): return dict(pal=RED, alts=(RED_W, RED_C))


def fur_band(T, rect, r0, r1, t0=0.92, t1=0.6, ragged_below=False):
    x0, y0, x1, y1 = rect
    for r in range(r0, r1 + 1):
        t = t0 + (t1 - t0) * (r - r0) / max(1, r1 - r0)
        for x in range(x0, x1): T.px(x, y0 + r, tone(FUR, t, x, y0 + r, 0.12, T.seed, (FUR_W,)))
    if ragged_below and y0 + r1 + 1 < y1:
        for x in range(x0, x1):
            if h2(x, y0, T.seed + 5) < 0.45: T.px(x, y0 + r1 + 1, tone(FUR, t1 - 0.1, x, y0 + r1 + 1, 0.08, T.seed))


def sleeves(T, pal, alts=(), cuff=FUR, cuff_alts=(), glove=None, folds=(1,)):
    """Upper arms in cloth with a cuff at the elbow end; crossed forearms: sleeve ends, cuffs, hands (skin or gloves)."""
    for f in ("top", "right", "left", "back", "front"):
        T.cloth(ARM[f], pal, 0.78, 0.5, 0.1, folds, alts)
    T.cloth(ARM["bottom"], pal, 0.42, 0.38, 0.0, (), alts)
    for f in ("right", "left", "back", "front"):
        x0, y0, x1, y1 = ARM[f]
        for x in range(x0, x1):
            T.px(x, y1 - 1, tone(cuff, 0.62, x, y1 - 1, 0.08, T.seed, cuff_alts)); T.px(x, y1 - 2, tone(cuff, 0.86, x, y1 - 2, 0.08, T.seed, cuff_alts))
    for f in ("top", "bottom", "front", "back", "right", "left"):
        T.cloth(FORE[f], pal, 0.72, 0.46, 0.1, (), alts)
    for f in ("front", "top", "bottom", "back"):
        x0, y0, x1, y1 = FORE[f]
        for y in range(y0, y1):
            for x in (x0 + 2, x0 + 5): T.px(x, y, tone(cuff, 0.86 - 0.1 * (y - y0), x, y, 0.06, T.seed, cuff_alts))
            for x in (x0 + 3, x0 + 4):
                if glove: T.px(x, y, tone(glove, 0.72 - 0.12 * (y - y0), x, y, 0.08, T.seed))
                else: T.px(x, y, CLEAR)                                      # bare hands: the villager skin shows through


def hat_full(T, pal, alts, depth_front=3, depth_side=4, depth_back=6, trim=FUR, trim_alts=(FUR_W,), trim_rows=2, top_t=(0.86, 0.66)):
    """A soft hat on the hat layer: crown on top, cloth down each side to `depth`, a trim band; the face stays clear."""
    T.cloth(HAT["top"], pal, top_t[0], top_t[1], 0.08, (), alts)
    for f, depth in (("front", depth_front), ("right", depth_side), ("left", depth_side), ("back", depth_back)):
        x0, y0, x1, y1 = HAT[f]
        T.cloth((x0, y0, x1, y0 + depth), pal, 0.86, 0.6, 0.08, (3,) if f == "back" else (), alts)
        for k in range(trim_rows):
            r = y0 + depth + k
            for x in range(x0, x1):
                T.px(x, r, tone(trim, 0.9 - 0.25 * k, x, r, 0.1, T.seed, trim_alts))
    T.cloth(HAT["bottom"], pal, 0.35, 0.3, 0.0, (), alts)


def stripes(T, rect, pal_a, pal_b, every=2, t=0.72, offset=0):
    x0, y0, x1, y1 = rect
    for y in range(y0, y1):
        pal = pal_a if ((y - y0 + offset) // every) % 2 == 0 else pal_b
        for x in range(x0, x1):
            tt = t - (0.12 if x in (x0, x1 - 1) else 0)
            T.px(x, y, tone(pal, tt, x, y, 0.06, T.seed))


def body_under(T, pal, alts=()):
    for f in ("top", "right", "left", "back", "front", "bottom"): T.cloth(BODY[f], pal, 0.7, 0.45, 0.1, (2, 5), alts)


# ================================================================================================ SANTA
def santa():
    T = Tex(11)
    S = red_suit_shades()
    fx, fy = HEAD["front"][0], HEAD["front"][1]
    # head: hair/beard over the villager head; the face itself (skin, eyes) stays the villager's
    T.cloth(HEAD["back"], FUR, 0.86, 0.5, 0.08, (2, 5), (FUR_W,))
    for f in ("right", "left"):
        x0, y0, x1, y1 = HEAD[f]
        T.cloth((x0, y0 + 3, x1, y1), FUR, 0.9, 0.5, 0.0, (), (FUR_W,))
        front_col = x1 - 1 if f == "right" else x0                         # the column next to the face
        ear = x0 + 3 if f == "right" else x0 + 4
        for y in (y0 + 5, y0 + 6): T.px(ear, y, T.skin(ear, y, (8, -4, -4)))  # ears peeking through the hair
        for y in range(y0 + 3, y0 + 5): T.px(front_col, y, T.skin(front_col, y))
    T.cloth(HEAD["top"], FUR, 0.86, 0.7, 0.0)
    T.cloth(HEAD["bottom"], FUR, 0.62, 0.5, 0.0)
    # bushy white eyebrows replace the villager's dark unibrow (row 5), a fringe of white hair at the temples
    for c in range(8):
        T.px(fx + c, fy + 5, tone(FUR, 0.95 if c in (1, 2, 5, 6) else (0.7 if c in (0, 7) else 0.55), fx + c, fy + 5, 0.04))
    T.px(fx + 3, fy + 5, T.skin(fx + 3, fy + 5)); T.px(fx + 4, fy + 5, T.skin(fx + 4, fy + 5))
    for r in (3, 4, 6): T.px(fx, fy + r, tone(FUR, 0.62, fx, fy + r)); T.px(fx + 7, fy + r, tone(FUR, 0.62, fx + 7, fy + r))
    # rosy cheeks, moustache (curling up at the ends), beard over the chin
    for c in (1, 6): T.px(fx + c, fy + 7, T.skin(fx + c, fy + 7, (34, -10, -6)))
    for c in (0, 7): T.px(fx + c, fy + 7, tone(FUR, 0.78, fx + c, fy + 7, 0.05))
    for c in range(2, 6): T.px(fx + c, fy + 7, tone(FUR, 0.98 if c in (2, 5) else 0.9, fx + c, fy + 7, 0.03))
    for c in range(8): T.px(fx + c, fy + 8, tone(FUR, 0.92 if 1 <= c <= 6 else 0.7, fx + c, fy + 8, 0.05))
    for c in range(8): T.px(fx + c, fy + 9, tone(FUR, 0.8 if 1 <= c <= 6 else 0.6, fx + c, fy + 9, 0.06))
    # rosy nose: the villager nose, tinted
    for f in NOSE:
        x0, y0, x1, y1 = NOSE[f]
        for y in range(y0, y1):
            for x in range(x0, x1):
                if BASE[y][x][3]: T.px(x, y, T.skin(x, y, (46, -8, -4), 1.0))
    T.at(NOSE["front"], [(0, 3), (1, 3)], tone(FUR, 0.9, 0, 0))             # the moustache tucks under the nose tip
    # hat: red, fur trim over the forehead, the floppy tip hangs down the back with a pom-pom
    hat_full(T, S["pal"], S["alts"], depth_front=2, depth_side=3, depth_back=5)
    bx, by = HAT["back"][0], HAT["back"][1]
    for (x, y) in [(4, 5), (5, 5), (4, 6), (5, 6)]: T.px(bx + x, by + y, tone(S["pal"], 0.5, bx + x, by + y))
    for (x, y) in [(3, 7), (4, 7), (5, 7), (6, 7), (3, 8), (4, 8), (5, 8), (6, 8), (4, 9), (5, 9)]:      # pom-pom
        T.px(bx + x, by + y, tone(FUR, 0.95 - 0.12 * (y - 7), bx + x, by + y, 0.06))
    tx, ty = HAT["top"][0], HAT["top"][1]
    for (x, y) in [(3, 0), (4, 0), (3, 1), (4, 1)]: T.px(tx + x, ty + y, tone(S["pal"], 0.95, tx + x, ty + y, 0.04))  # the fold where the tip bends back
    # coat
    body_under(T, S["pal"], S["alts"])
    for f in SIDES:
        T.cloth(ROBE[f], S["pal"], 0.78, 0.4, 0.14, (2, 5) if f in ("front", "back") else (2,), S["alts"])
    T.cloth(ROBE["top"], S["pal"], 0.7, 0.6, 0.0, (), S["alts"])
    T.cloth(ROBE["bottom"], FUR, 0.5, 0.5, 0.0)
    for f in SIDES:
        T.row(ROBE[f], 8, BLACK, 0.8); T.row(ROBE[f], 9, BLACK, 0.45)        # belt
        fur_band(T, ROBE[f], 17, 19, 0.95, 0.62)                            # fur hem
    rf = ROBE["front"]
    for r in list(range(0, 8)) + list(range(10, 17)):                        # fur down the front opening
        T.px(rf[0] + 3, rf[1] + r, tone(FUR, 0.9, rf[0] + 3, rf[1] + r, 0.05)); T.px(rf[0] + 4, rf[1] + r, tone(FUR, 0.72, rf[0] + 4, rf[1] + r, 0.05))
    T.at(rf, [(2, 8), (3, 8), (4, 8), (5, 8)], GOLD[3]); T.at(rf, [(2, 9), (5, 9)], GOLD[1]); T.at(rf, [(3, 9), (4, 9)], BLACK[1])
    beard = [(1, 0), (2, 0), (3, 0), (4, 0), (5, 0), (6, 0), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1),
             (2, 2), (3, 2), (4, 2), (5, 2), (2, 3), (3, 3), (4, 3), (5, 3), (3, 4), (4, 4)]
    for (x, y) in beard: T.px(rf[0] + x, rf[1] + y, tone(FUR, 0.96 - 0.08 * y - 0.08 * (x in (1, 6)), rf[0] + x, rf[1] + y, 0.06))
    for (x, y) in [(1, 12), (2, 12)]: T.px(rf[0] + x, rf[1] + y, HOLLY[1])  # a sprig of holly on the coat
    T.px(rf[0] + 2, rf[1] + 13, HOLLY[0]); T.px(rf[0] + 1, rf[1] + 13, BERRY)
    rt = ROBE["top"]
    for y in range(rt[1], rt[3]):
        for x in range(rt[0], rt[2]):
            if y >= rt[3] - 3: T.px(x, y, tone(FUR, 0.82, x, y, 0.08))       # fur collar / beard over the shoulders
    sleeves(T, S["pal"], S["alts"], glove=BLACK)
    # legs: red trousers then tall black boots with a turned-down cuff
    for f in SIDES:
        x0, y0, x1, y1 = LEG[f]
        T.cloth((x0, y0, x1, y1 - 5), S["pal"], 0.6, 0.45, 0.1, (), S["alts"])
        T.cloth((x0, y1 - 5, x1, y1), BLACK, 0.85, 0.35, 0.1)
        T.row(LEG[f], 7, BLACK, 0.98)
    T.cloth(LEG["top"], S["pal"], 0.5, 0.5, 0.0); T.cloth(LEG["bottom"], BLACK, 0.2, 0.2, 0.0)
    return T.img


# ================================================================================================ MRS CLAUS
def mrs_claus():
    T = Tex(23)
    S = red_suit_shades()
    fx, fy = HEAD["front"][0], HEAD["front"][1]
    # face: thin silver brows, round gold glasses around the villager eyes, rosy cheeks, a red smile
    for c in (1, 2, 5, 6): T.px(fx + c, fy + 4, tone(HAIR, 0.55, fx + c, fy + 4, 0.04))
    for c in (0, 3, 4, 7): T.px(fx + c, fy + 5, T.skin(fx + c, fy + 5))
    for c in (1, 2, 5, 6): T.px(fx + c, fy + 5, GOLD[2])                    # top of the frames (over the unibrow)
    for c in (0, 3, 4, 7): T.px(fx + c, fy + 6, GOLD[1] if c in (0, 7) else GOLD[2])  # frame sides + bridge
    for c in (1, 2, 5, 6): T.px(fx + c, fy + 7, GOLD[1])                    # bottom of the frames
    for c in (0, 7): T.px(fx + c, fy + 7, T.skin(fx + c, fy + 7, (36, -10, -6)))
    for c in range(1, 7): T.px(fx + c, fy + 8, T.skin(fx + c, fy + 8))      # replace the villager's frown...
    T.at(HEAD["front"], [(2, 8), (5, 8)], (150, 40, 52, 255))               # ...with a smile in red lipstick
    T.at(HEAD["front"], [(2, 9), (3, 9), (4, 9), (5, 9)], T.skin(fx + 2, fy + 9))
    for f in NOSE:                                                           # a slightly rosy nose too
        x0, y0, x1, y1 = NOSE[f]
        for y in range(y0, y1):
            for x in range(x0, x1):
                if BASE[y][x][3]: T.px(x, y, T.skin(x, y, (20, -4, -2)))
    # hair: silver-white, a fringe with a side parting, curls over the ears, a bun at the back; red ribbon + holly
    for f in ("top",): T.cloth(HAT["top"], HAIR, 0.92, 0.75, 0.06)
    for f, depth in (("front", 2), ("right", 7), ("left", 7), ("back", 9)):
        x0, y0, x1, y1 = HAT[f]
        T.cloth((x0, y0, x1, y0 + depth), HAIR, 0.92, 0.55, 0.06, (2, 5) if f == "back" else (1, 4))
    hx, hy = HAT["front"][0], HAT["front"][1]
    for (x, y) in [(0, 2), (1, 2), (0, 3), (7, 2), (6, 2), (7, 3), (2, 2)]: T.px(hx + x, hy + y, tone(HAIR, 0.7, hx + x, hy + y, 0.05))
    T.px(hx + 3, hy + 1, tone(HAIR, 0.4, hx + 3, hy + 1, 0.02))             # the parting
    for f in ("right", "left"):                                              # leave the ear/cheek area of the side faces open
        x0, y0, x1, y1 = HAT[f]
        near_face = x1 - 1 if f == "right" else x0
        for y in range(y0 + 4, y0 + 7): T.px(near_face, y, CLEAR); T.px(near_face + (-1 if f == "right" else 1), y, CLEAR)
    bx, by = HAT["back"][0], HAT["back"][1]
    for (x, y) in [(2, 1), (3, 1), (4, 1), (5, 1), (2, 2), (5, 2), (2, 3), (3, 3), (4, 3), (5, 3)]:
        T.px(bx + x, by + y, tone(HAIR, 0.98, bx + x, by + y, 0.04))       # the bun
    for (x, y) in [(3, 2), (4, 2)]: T.px(bx + x, by + y, tone(HAIR, 0.66, bx + x, by + y, 0.04))
    for f in ("right", "left", "back"):                                      # ribbon round the bun
        T.row(HAT[f], 4, S["pal"], 0.7, var=0.05)
    for (x, y) in [(3, 4), (4, 4), (2, 5), (5, 5)]: T.px(bx + x, by + y, tone(S["pal"], 0.85, bx + x, by + y, 0.04))   # the bow
    lx, ly = HAT["left"][0], HAT["left"][1]
    for (x, y) in [(2, 3), (3, 3), (3, 2)]: T.px(lx + x, ly + y, HOLLY[1])
    T.px(lx + 4, ly + 3, BERRY); T.px(lx + 4, ly + 2, (226, 50, 52, 255))
    T.cloth(HAT["bottom"], HAIR, 0.5, 0.5, 0.0)
    # dress: red with a white fur collar, cuffs and hem, a frilled white apron with a holly pocket
    body_under(T, S["pal"], S["alts"])
    for f in SIDES:
        T.cloth(ROBE[f], S["pal"], 0.76, 0.42, 0.12, (2, 5) if f in ("front", "back") else (2,), S["alts"])
        T.row(ROBE[f], 6, S["pal"], 0.3)                                     # waist seam
        fur_band(T, ROBE[f], 18, 19, 0.92, 0.66)
    T.cloth(ROBE["top"], FUR, 0.8, 0.7, 0.0, (), (FUR_W,))
    T.cloth(ROBE["bottom"], FUR, 0.5, 0.5, 0.0)
    rf = ROBE["front"]
    for r in range(0, 2): T.row(rf, r, FUR, 0.92 - 0.2 * r, cols=range(1, 7))   # fur collar
    for r in range(7, 17):                                                  # apron
        for c in range(1, 7):
            T.px(rf[0] + c, rf[1] + r, tone(APRON, 0.82 - 0.03 * (r - 7) - (0.12 if c in (1, 6) else 0), rf[0] + c, rf[1] + r, 0.08))
    for c in range(1, 7):                                                   # frill along the bottom of the apron
        T.px(rf[0] + c, rf[1] + 17, tone(APRON, 0.9, rf[0] + c, rf[1] + 17, 0.04) if c % 2 else tone(S["pal"], 0.5, rf[0] + c, rf[1] + 17))
    for c in range(0, 8): T.px(rf[0] + c, rf[1] + 6, tone(APRON, 0.6, rf[0] + c, rf[1] + 6, 0.04))   # apron strings at the waist
    for (x, y) in [(2, 11), (3, 11), (4, 11), (5, 11), (2, 12), (5, 12), (2, 13), (3, 13), (4, 13), (5, 13)]:
        T.px(rf[0] + x, rf[1] + y, tone(APRON, 0.55, rf[0] + x, rf[1] + y, 0.04))      # pocket
    T.at(rf, [(3, 12)], HOLLY[1]); T.at(rf, [(4, 12)], BERRY)
    for (x, y) in [(3, 3), (4, 3), (3, 4), (4, 4)]: T.px(rf[0] + x, rf[1] + y, GOLD[3] if (x + y) % 2 else GOLD[2])   # brooch
    sleeves(T, S["pal"], S["alts"])                                          # bare hands
    for f in SIDES:                                                          # long skirt to the floor, little black shoes
        x0, y0, x1, y1 = LEG[f]
        T.cloth((x0, y0, x1, y1 - 2), S["pal"], 0.55, 0.42, 0.1, (), S["alts"])
        fur_band(T, LEG[f], 8, 9, 0.9, 0.7)
        T.cloth((x0, y1 - 2, x1, y1), BLACK, 0.7, 0.4, 0.05)
    T.cloth(LEG["top"], S["pal"], 0.5, 0.5, 0.0); T.cloth(LEG["bottom"], BLACK, 0.2, 0.2, 0.0)
    return T.img


# ================================================================================================ ELVES
def elf(head=False):
    T = Tex(37 if not head else 41)
    G = dict(pal=GREEN, alts=(GREEN_Y, GREEN_B))
    R = red_suit_shades()
    coat = R if head else G                                                  # the Head Elf wears red, the elves green
    hatc = G if head else R
    fx, fy = HEAD["front"][0], HEAD["front"][1]
    # pointed ears on the sides of the head (painted in tinted villager skin): a darker rim, a pink inside, tip up and back
    for f in ("right", "left"):
        x0, y0, x1, y1 = HEAD[f]
        mid = x0 + 4 if f == "right" else x0 + 3
        b = -1 if f == "right" else 1
        for (dx, dy) in [(0, 7), (b, 7), (-b, 6), (-b, 5), (2 * b, 6), (2 * b, 5), (2 * b, 4), (3 * b, 3), (3 * b, 2), (2 * b, 2), (b, 3)]:
            T.px(mid + dx, y0 + dy, T.skin(mid + dx, y0 + dy, (0, 0, 0), 0.8))
        for (dx, dy) in [(0, 6), (0, 5), (b, 6), (b, 5), (b, 4), (2 * b, 3)]:
            T.px(mid + dx, y0 + dy, T.skin(mid + dx, y0 + dy, (34, -6, -4), 1.04))
    for c in (1, 6): T.px(fx + c, fy + 7, T.skin(fx + c, fy + 7, (26, -6, -4)))   # rosy cheeks
    if head:                                                                 # Jingle: round spectacles and smart brows
        for c in (1, 2, 5, 6): T.px(fx + c, fy + 4, tone(BROWN, 0.5, fx + c, fy + 4, 0.04))
        for c in (0, 3, 4, 7): T.px(fx + c, fy + 5, T.skin(fx + c, fy + 5))
        for c in (1, 2, 5, 6): T.px(fx + c, fy + 5, GOLD[3])
        for c in (0, 3, 4, 7): T.px(fx + c, fy + 6, GOLD[2])
        for c in (1, 2, 5, 6): T.px(fx + c, fy + 7, GOLD[1])
    # hat: a pointed stocking cap, the tip flopping down the back to a bell; striped trim
    hat_full(T, hatc["pal"], hatc["alts"], 2, 3, 6, trim=(GOLD if head else FUR), trim_alts=(), trim_rows=1)
    for f in ("front", "right", "left", "back"):                            # trim: little candy stripes (red/white or gold/red)
        x0, y0, x1, y1 = HAT[f]
        r = {"front": 2, "right": 3, "left": 3, "back": 6}[f]
        for x in range(x0, x1):
            if (x - x0) % 2 == 1: T.px(x, y0 + r, tone(R["pal"] if not head else R["pal"], 0.75, x, y0 + r, 0.05))
    tx, ty = HAT["top"][0], HAT["top"][1]
    for (x, y) in [(3, 2), (4, 2), (3, 3), (4, 3), (4, 4), (3, 4)]: T.px(tx + x, ty + y, tone(hatc["pal"], 0.98, tx + x, ty + y, 0.03))   # the peak
    bx, by = HAT["back"][0], HAT["back"][1]
    for (x, y) in [(3, 7), (4, 7), (4, 8)]: T.px(bx + x, by + y, tone(hatc["pal"], 0.55, bx + x, by + y, 0.04))
    for (x, y, c) in [(3, 8, GOLD[3]), (5, 8, GOLD[2]), (3, 9, GOLD[1]), (4, 9, GOLD[2]), (5, 9, GOLD[1])]: T.px(bx + x, by + y, c)   # bell
    T.px(bx + 4, by + 9, (60, 40, 10, 255))
    if head:                                                                 # holly on Jingle's hat
        rx, ry = HAT["right"][0], HAT["right"][1]
        T.at(HAT["right"], [(4, 1), (5, 1), (5, 2)], HOLLY[1]); T.at(HAT["right"], [(3, 2)], BERRY); T.at(HAT["right"], [(4, 2)], (230, 60, 60, 255))
    # tunic: knee-length with a pointed (zig-zag) hem and collar, a belt with a big gold buckle
    body_under(T, coat["pal"], coat["alts"])
    HEM = 12
    for f in SIDES:
        x0, y0, x1, y1 = ROBE[f]
        T.cloth((x0, y0, x1, y0 + HEM + 1), coat["pal"], 0.78, 0.48, 0.12, (2, 5) if f in ("front", "back") else (2,), coat["alts"])
        # below the tunic the robe box wraps both thighs (the biome clothes would show if it were left clear), so it
        # becomes candy-striped tights, matching the stockings on the legs underneath
        if head: stripes(T, (x0, y0 + HEM + 1, x1, y1), GREEN, WHITE_STRIPE, 2, 0.66, offset=1)
        else: stripes(T, (x0, y0 + HEM + 1, x1, y1), R["pal"], WHITE_STRIPE, 2, 0.68, offset=1)
        for x in range(x0, x1):                                              # zig-zag hem
            T.px(x, y0 + HEM, tone(GOLD if head else R["pal"], 0.7, x, y0 + HEM, 0.05))
            if (x - x0) % 2 == 0: T.px(x, y0 + HEM + 1, tone(GOLD if head else R["pal"], 0.5, x, y0 + HEM + 1, 0.05))
        T.row(ROBE[f], 7, BLACK if not head else DGREEN, 0.75); T.row(ROBE[f], 8, BLACK if not head else DGREEN, 0.45)
    T.cloth(ROBE["top"], coat["pal"], 0.7, 0.6, 0.0, (), coat["alts"])
    rf = ROBE["front"]
    T.at(rf, [(2, 7), (3, 7), (4, 7), (5, 7)], GOLD[3]); T.at(rf, [(2, 8), (5, 8)], GOLD[1]); T.at(rf, [(3, 8), (4, 8)], (BLACK if not head else DGREEN)[1])
    collar = GOLD if head else R["pal"]
    for c in range(8):                                                       # pointed collar
        T.px(rf[0] + c, rf[1], tone(collar, 0.85, rf[0] + c, rf[1], 0.04))
        if c % 2 == 0: T.px(rf[0] + c, rf[1] + 1, tone(collar, 0.6, rf[0] + c, rf[1] + 1, 0.04))
    rt = ROBE["top"]
    for y in range(rt[3] - 2, rt[3]):
        for x in range(rt[0], rt[2]): T.px(x, y, tone(collar, 0.8, x, y, 0.06))
    for r in (3, 5, 10): T.at(rf, [(3, r)], GOLD[3] if head else GOLD[2])   # buttons
    if head:                                                                 # gold trim down the front + a star badge
        for r in range(2, 12):
            if r not in (7, 8): T.px(rf[0] + 4, rf[1] + r, tone(GOLD, 0.7, rf[0] + 4, rf[1] + r, 0.04))
        for (x, y, c) in [(6, 3, GOLD[4]), (5, 4, GOLD[3]), (6, 4, GOLD[4]), (7, 4, GOLD[3]), (6, 5, GOLD[2])]: T.px(rf[0] + x, rf[1] + y, c)
    sleeves(T, coat["pal"], coat["alts"], cuff=(GOLD if head else R["pal"]))
    # legs: candy-stripe stockings, then curly-toed shoes
    for f in SIDES:
        x0, y0, x1, y1 = LEG[f]
        if head: stripes(T, (x0, y0, x1, y1 - 3), GREEN, WHITE_STRIPE, 2, 0.7)
        else: stripes(T, (x0, y0, x1, y1 - 3), R["pal"], WHITE_STRIPE, 2, 0.72)
        T.cloth((x0, y1 - 3, x1, y1), (R["pal"] if head else DGREEN), 0.8, 0.45, 0.08)
    T.at(LEG["front"], [(1, 9), (2, 9)], GOLD[3])                            # a bell on each shoe
    T.cloth(LEG["top"], GREEN, 0.5, 0.5, 0.0); T.cloth(LEG["bottom"], DGREEN, 0.2, 0.2, 0.0)
    return T.img


# ------------------------------------------------------------------------------------------------ write the pack
# Santa, Mrs Claus, Jingle and the elves are all NITWITS (no job, never take one) whose
# costume is a villager *type* (biome skin) that no villager in this world has: Oh The Biomes We've Gone's red_rock,
# salem and skyris (Jingle shares the elves' skyris costume). A type only changes looks, never jobs, so no real profession's texture is touched. The vanilla
# nitwit overlay (the green robe) is replaced with a fully transparent one so the type costume shows; ordinary nitwits
# simply show their own biome clothes instead.
COSTUMES = [
    ("Santa Claus", "biomeswevegone", "type", "salem", santa),
    ("Mrs Claus", "biomeswevegone", "type", "red_rock", mrs_claus),
    ("Elf", "biomeswevegone", "type", "skyris", lambda: elf(False)),
]
PACK = os.path.join(HERE, "atm10_santa")

if __name__ == "__main__":
    base = BASE; snow = png_io.read(SNOW_TEX)
    views = []
    d = os.path.join(PACK, "assets", "minecraft", "textures", "entity", "villager", "profession")
    os.makedirs(d, exist_ok=True)
    png_io.write(os.path.join(d, "nitwit.png"), [[CLEAR] * 64 for _ in range(64)])
    for title, ns, kind, name, fn in COSTUMES:
        img = fn()
        d = os.path.join(PACK, "assets", ns, "textures", "entity", "villager", kind)
        os.makedirs(d, exist_ok=True)
        png_io.write(os.path.join(d, name + ".png"), img)
        with open(os.path.join(d, name + ".png.mcmeta"), "w") as f: json.dump({"villager": {"hat": "full"}}, f, indent=2)
        layers = [(base, True), (snow, False), (img, True)] if kind == "profession" else [(base, True), (img, True)]
        sc = 1.0 if "Claus" in title else (0.6 if title == "Elf" else 0.72)
        views.append(villager_render.render(layers, 0, 0, k=8, scale=sc, size=(26, 40)))
        views.append(villager_render.render(layers, math.radians(-38), math.radians(-14), k=8, scale=sc, size=(26, 40)))
        views.append(villager_render.render(layers, math.radians(150), math.radians(-14), k=8, scale=sc, size=(26, 40)))
        print("wrote", title, "->", ns + ":" + name, "(" + kind + ")")
    png_io.write(os.path.join(HERE, "preview_npcs.png"), villager_render.sheet(views))
    zpath = os.path.join(HERE, "ATM10_North_Pole_Santa.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(PACK):
            for f in files:
                p = os.path.join(root, f); z.write(p, os.path.relpath(p, PACK).replace(os.sep, "/"))
    print("zip", zpath, "sha1", hashlib.sha1(open(zpath, "rb").read()).hexdigest())
