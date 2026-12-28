# A made-up update file for the RT-900 BT: the shape of Radtel's, nothing of its content. made_anc.py out.anc   (the plain one goes to out.anc.plain)
# What the parts are for is in docs/hardware.md of MIKA-RT-900-BT
import random, struct, sys
T = []
for i in range(256):
    c = i << 8
    for _ in range(8): c = ((c << 1) ^ 0x1021 if c & 0x8000 else c << 1) & 0xffff
    T.append(c)
def crc(b, c=0):
    for v in b: c = (c << 8 & 0xffff) ^ T[c >> 8 ^ v]
    return c
def keyed(b, key, n, addr=False):  # the chip's scrambling: a running key that starts again every n bytes. The same both ways
    o = bytearray(b)
    for i in range(0, len(b), n):
        k = (key ^ i >> 2) & 0xffff if addr else key
        for j in range(i, min(i + n, len(b))): o[j] ^= k & 255; k = ((k << 1) ^ (0x1021 if k & 0x8000 else 0)) & 0xffff
    return bytes(o)
def letters(f):  # Radtel's own on top of it. The same both ways, too
    o = bytearray(f); N = -(-len(f) // 1024)
    for b in range(2, N - 2):
        w = {1: b'KDHT', 2: b'RBGI'}.get(b % 3)
        if w:
            for i in range(b * 1024, b * 1024 + 1024):
                x, k = o[i], w[i & 3]
                if x not in (0, 255, k, k ^ 255): o[i] = x ^ k
    return bytes(o)
def entry(name, at, n, data, kind, last=0): b = struct.pack('<HIIBBH16s', crc(data), at, n, kind, 255, last, name.encode()); return crc(b).to_bytes(2, 'little') + b
def image(size, texts, key, rnd):
    app = bytearray(rnd.randbytes(size - 0x3000 - 0x400)); o = 0x5000
    for t in texts: app[o:o + len(t) + 2] = b'\0' + t.encode() + b'\0'; o += 64
    app = bytes(app); area = entry('app_area_head', 0x1e00100, len(app) + 0x100, b'', 0x83) + entry('app.bin', 0x100, len(app), app, 0x82) + entry('VM', 0xcf000, 0x1c000, b'', 0x12, 1); area = keyed((area.ljust(0x100, b'\xff') + app).ljust(size - 0x3000, b'\xff'), key, 32, True)
    boot = rnd.randbytes(0x1fe8); head = [entry('', 0xff000, 0x1000, b'', 0), entry('uboot.boot', 0xa0, len(boot), boot, 0), entry('app_dir_head', 0x3000, 0xffffffff, b'', 0x81, 1)]
    return (b''.join(keyed(e, 0xffff, 32) for e in head).ljust(0xa0, b'\xff') + boot).ljust(0x3000, b'\xff') + area
def make(texts=('PROGRAMBT80U', 'V1.1B', 'V1.20P'), key=0xc70f, chip='AC695X', size=0x80000, seed=1):
    rnd = random.Random(seed); loader = rnd.randbytes(9000); ota = [('ble_ota.bin', rnd.randbytes(3000)), ('uart_user.bin', loader)]; at = 64; o = b''; d = b''
    for k, (n, b) in enumerate(ota): o += entry(n, at, len(b), b, 0x41); d += b; at += len(b)
    parts = [('flash.bin', image(size, texts, key, rnd)), ('isd_config.ini', rnd.randbytes(500)), ('ota.bin', o + d), ('flash2.bin', image(size - 0x1000, texts, key, rnd))]
    pos = 0x400; body = b''; ents = b''
    for i, (n, b) in enumerate(parts):
        e = struct.pack('<HIIII', i, crc(b) if n.endswith('.bin') else 0x1234, pos, len(b), len(b)).ljust(62, b'\0') + n.encode().ljust(16, b'\0'); ents += keyed(crc(e).to_bytes(2, 'little') + e, 0xffff, 80); b = b.ljust(-(-len(b) // 32) * 32, b'\xff'); body += b; pos += len(b)
    pos += 64; h = struct.pack('<HIHHI', 0, pos, len(parts), 4, 512) + chip.encode().ljust(48, b'\0'); f = (keyed(crc(h).to_bytes(2, 'little') + h, 0xffff, 64) + ents).ljust(0x400, b'\xff') + body + b'JLUFW'.rjust(53, b'\0').ljust(64, b'\0')
    return f
if __name__ == '__main__': f = make(); open(sys.argv[1], 'wb').write(letters(f)); open(sys.argv[1] + '.plain', 'wb').write(f)
