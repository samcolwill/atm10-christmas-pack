"""Software preview of the vanilla villager model (VillagerModel geometry + UVs), so costume textures can be checked
without starting the game. render(layers, yaw, pitch, k) -> RGBA image; layers = [(texture, show_hat)] drawn in order,
like the game: base villager.png, then the biome-type overlay (hat hidden when the profession's mcmeta says hat=full),
then the profession overlay."""
import math

# (name, uv, origin(x,y,z), size(w,h,d), inflate, mirror, part)   - model units, y points down, the face looks to -z
PARTS = {
    "head": dict(pivot=(0, 0, 0), rot=0.0, boxes=[((0, 0), (-4, -10, -4), (8, 10, 8), 0.0, False)]),
    "hat": dict(pivot=(0, 0, 0), rot=0.0, boxes=[((32, 0), (-4, -10, -4), (8, 10, 8), 0.51, False)], hat=True),
    "nose": dict(pivot=(0, -2, 0), rot=0.0, boxes=[((24, 0), (-1, -1, -6), (2, 4, 2), 0.0, False)]),
    "body": dict(pivot=(0, 0, 0), rot=0.0, boxes=[((16, 20), (-4, 0, -3), (8, 12, 6), 0.0, False),
                                                  ((0, 38), (-4, 0, -3), (8, 20, 6), 0.5, False)]),
    "arms": dict(pivot=(0, 3, -1), rot=-0.75, boxes=[((44, 22), (-8, -2, -2), (4, 8, 4), 0.0, False),
                                                     ((44, 22), (4, -2, -2), (4, 8, 4), 0.0, True),
                                                     ((40, 38), (-4, 2, -2), (8, 4, 4), 0.0, False)]),
    "right_leg": dict(pivot=(-2, 12, 0), rot=0.0, boxes=[((0, 22), (-2, 0, -2), (4, 12, 4), 0.0, False)]),
    "left_leg": dict(pivot=(2, 12, 0), rot=0.0, boxes=[((0, 22), (-2, 0, -2), (4, 12, 4), 0.0, True)]),
}


def faces(uv, org, size, inf, mirror):
    """Yield (texel_rect_origin, texel (tu, tv), 4 corners) for every texel of every face of one cube."""
    u, v = uv; w, h, d = size
    x0, y0, z0 = org[0] - inf, org[1] - inf, org[2] - inf
    X, Y, Z = (w + 2 * inf) / w, (h + 2 * inf) / h, (d + 2 * inf) / d          # inflated size per texel
    def P(i, j, k): return (x0 + i * X, y0 + j * Y, z0 + k * Z)
    out = []
    # front (z = z0): texture column i -> x = i  (character's right is -x, shown on the viewer's left)
    for i in range(w):
        for j in range(h): out.append(((u + d + i, v + d + j), [P(i, j, 0), P(i + 1, j, 0), P(i + 1, j + 1, 0), P(i, j + 1, 0)]))
    # back (z = z1): column 0 at +x
    for i in range(w):
        for j in range(h): out.append(((u + 2 * d + w + i, v + d + j), [P(w - i, j, d), P(w - i - 1, j, d), P(w - i - 1, j + 1, d), P(w - i, j + 1, d)]))
    # right side (x = x0): column 0 at the back
    for i in range(d):
        for j in range(h): out.append(((u + i, v + d + j), [P(0, j, d - i), P(0, j, d - i - 1), P(0, j + 1, d - i - 1), P(0, j + 1, d - i)]))
    # left side (x = x1): column 0 at the front
    for i in range(d):
        for j in range(h): out.append(((u + d + w + i, v + d + j), [P(w, j, i), P(w, j, i + 1), P(w, j + 1, i + 1), P(w, j + 1, i)]))
    # top (y = y0): row d-1 next to the front
    for i in range(w):
        for j in range(d): out.append(((u + d + i, v + j), [P(i, 0, d - j), P(i + 1, 0, d - j), P(i + 1, 0, d - j - 1), P(i, 0, d - j - 1)]))
    # bottom (y = y1): row 0 next to the front
    for i in range(w):
        for j in range(d): out.append(((u + d + w + i, v + j), [P(i, h, j), P(i + 1, h, j), P(i + 1, h, j + 1), P(i, h, j + 1)]))
    if mirror:   # mirrored cube: same texture, geometry flipped about the cube's centre in x
        cx = org[0] + w / 2
        out = [(t, [(2 * cx - p[0], p[1], p[2]) for p in q]) for t, q in out]
    return out


def render(layers, yaw=0.0, pitch=0.0, k=10, scale=1.0, size=(36, 36), bg=(0, 0, 0, 0), light=True):
    W, H = int(size[0] * k), int(size[1] * k)
    img = [[bg] * W for _ in range(H)]
    zb = [[1e9] * W for _ in range(H)]
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    def project(p):
        x, y, z = p[0] * scale, (p[1] - 24) * scale + 24 - 7, p[2] * scale      # feet stay on the ground; centre the model
        x, z = x * cy + z * sy, -x * sy + z * cy                                   # yaw about y
        y, z = y * cp - z * sp, y * sp + z * cp                                    # pitch about x
        return (x + size[0] / 2) * k, (y + size[1] / 2) * k, z
    for li, (tex, show_hat) in enumerate(layers):
        for name, part in PARTS.items():
            if part.get("hat") and not show_hat: continue
            px_, py_, pz_ = part["pivot"]; r = part["rot"]; cr, sr = math.cos(r), math.sin(r)
            for (uv, org, sz, inf, mir) in part["boxes"]:
                # head children (hat, nose) and everything else are attached at y=0; nose/hat pivots are inside the head
                for (tu, tv), quad in faces(uv, org, sz, inf, mir):
                    c = tex[tv][tu]
                    if c[3] < 128: continue
                    q = []
                    for (x, y, z) in quad:
                        y2, z2 = y * cr - z * sr, y * sr + z * cr                  # part rotation about x at its pivot
                        q.append(project((x + px_, y2 + py_, z2 + pz_)))
                    # simple directional shading by face normal (the game shades sides darker)
                    shade = 1.0
                    if light:
                        ax, ay, az = q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2]
                        bx, by, bz = q[3][0] - q[0][0], q[3][1] - q[0][1], q[3][2] - q[0][2]
                        nx, ny, nz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
                        ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1
                        shade = 0.62 + 0.38 * abs(nz / ln) + 0.1 * (-ny / ln if ny < 0 else 0)
                    col = tuple(min(255, int(c[i] * shade)) for i in range(3)) + (255,)
                    xs = [p[0] for p in q]; ys = [p[1] for p in q]
                    zc = sum(p[2] for p in q) / 4 - li * 0.001
                    for Y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
                        for X_ in range(max(0, int(min(xs))), min(W, int(max(xs)) + 1)):
                            if inside(X_ + 0.5, Y + 0.5, q) and zc <= zb[Y][X_]:
                                zb[Y][X_] = zc; img[Y][X_] = col
    return img


def inside(x, y, q):
    s = 0
    for i in range(4):
        x1, y1 = q[i][0], q[i][1]; x2, y2 = q[(i + 1) % 4][0], q[(i + 1) % 4][1]
        c = (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)
        if c != 0:
            if s == 0: s = 1 if c > 0 else -1
            elif (c > 0) != (s > 0): return False
    return True


def sheet(views, gap=6, bg=(58, 64, 82, 255)):
    """Put several RGBA images side by side on one background."""
    H = max(len(v) for v in views); W = sum(len(v[0]) for v in views) + gap * (len(views) + 1)
    out = [[bg] * W for _ in range(H + 2 * gap)]
    x = gap
    for v in views:
        for y, row in enumerate(v):
            for i, c in enumerate(row):
                if c[3]: out[y + gap][x + i] = c
        x += len(v[0]) + gap
    return out
