"""Tiny pure-Python PNG reader/writer (8-bit RGB/RGBA/palette, non-interlaced) for texture work without Pillow."""
import struct, zlib


def read(path):
    data = open(path, 'rb').read()
    assert data[:8] == b'\x89PNG\r\n\x1a\n'
    pos, idat, plte, trns = 8, b'', None, None
    while pos < len(data):
        n, t = struct.unpack('>I4s', data[pos:pos + 8]); body = data[pos + 8:pos + 8 + n]; pos += 12 + n
        if t == b'IHDR': w, h, bd, ct, _, _, il = struct.unpack('>IIBBBBB', body)
        elif t == b'PLTE': plte = [tuple(body[i:i + 3]) for i in range(0, len(body), 3)]
        elif t == b'tRNS': trns = body
        elif t == b'IDAT': idat += body
    assert bd == 8 and il == 0, 'only 8-bit non-interlaced'
    ch = {6: 4, 2: 3, 3: 1, 0: 1, 4: 2}[ct]
    raw = zlib.decompress(idat); stride = w * ch; out = []; prev = bytearray(stride); p = 0
    for y in range(h):
        f = raw[p]; line = bytearray(raw[p + 1:p + 1 + stride]); p += 1 + stride
        for i in range(stride):
            a = line[i - ch] if i >= ch else 0; b = prev[i]; c = prev[i - ch] if i >= ch else 0
            if f == 1: line[i] = (line[i] + a) & 255
            elif f == 2: line[i] = (line[i] + b) & 255
            elif f == 3: line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line; row = []
        for x in range(w):
            px = line[x * ch:(x + 1) * ch]
            if ct == 6: row.append(tuple(px))
            elif ct == 2: row.append(tuple(px) + (255,))
            elif ct == 3:
                i = px[0]; row.append(plte[i] + ((trns[i] if trns and i < len(trns) else 255),))
            elif ct == 0: row.append((px[0], px[0], px[0], 255))
            elif ct == 4: row.append((px[0], px[0], px[0], px[1]))
        out.append(row)
    return out


def write(path, img):
    h, w = len(img), len(img[0])
    raw = b''.join(b'\x00' + bytes(v for p in row for v in p) for row in img)
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def over(base, top):
    """Alpha-composite top onto base (same size)."""
    out = []
    for rb, rt in zip(base, top):
        row = []
        for b, t in zip(rb, rt):
            a = t[3] / 255
            if a >= 1: row.append(t)
            elif a <= 0: row.append(b)
            else: row.append(tuple(int(t[i] * a + b[i] * (1 - a)) for i in range(3)) + (max(b[3], t[3]),))
        out.append(row)
    return out


def scale(img, k, bg=(60, 60, 70, 255)):
    out = []
    for row in img:
        r = []
        for p in row: r += [p if p[3] else bg] * k
        out += [r[:] for _ in range(k)]
    return out
