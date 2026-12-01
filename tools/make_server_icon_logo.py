"""Makes the server-list icon (64x64 server-icon.png) from the 'How Herobrine Stole Christmas' logo, averaging blocks
of pixels so the small icon stays smooth. The old icon is kept as backups/server-icon-old.png.
  python -I make_server_icon_logo.py <logo.png>"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import png_io

def shrink(img, size):
    h, w = len(img), len(img[0]); out = []
    for oy in range(size):
        y0, y1 = oy * h // size, max(oy * h // size + 1, (oy + 1) * h // size)
        row = []
        for ox in range(size):
            x0, x1 = ox * w // size, max(ox * w // size + 1, (ox + 1) * w // size)
            acc = [0, 0, 0, 0]; n = 0
            for y in range(y0, y1, max(1, (y1 - y0) // 6)):          # sample a 6x6 grid inside each block (fast enough)
                for x in range(x0, x1, max(1, (x1 - x0) // 6)):
                    p = img[y][x]; a = p[3]
                    acc[0] += p[0] * a; acc[1] += p[1] * a; acc[2] += p[2] * a; acc[3] += a; n += 1
            a = acc[3] or 1
            row.append((acc[0] // a, acc[1] // a, acc[2] // a, acc[3] // n))
        out.append(row)
    return out

if __name__ == '__main__':
    logo = png_io.read(sys.argv[1])
    root = os.path.dirname(HERE)
    icon = os.path.join(root, 'server-icon.png')
    os.makedirs(os.path.join(HERE, 'backups'), exist_ok=True)
    if os.path.exists(icon) and not os.path.exists(os.path.join(HERE, 'backups', 'server-icon-old.png')):
        shutil.copy(icon, os.path.join(HERE, 'backups', 'server-icon-old.png'))
    shutil.copy(sys.argv[1], os.path.join(HERE, 'logo_how_herobrine_stole_christmas.png'))
    png_io.write(icon, shrink(logo, 64))
    png_io.write(os.path.join(HERE, 'preview_server_icon.png'), png_io.scale(shrink(logo, 64), 4))
    print('wrote', icon)
