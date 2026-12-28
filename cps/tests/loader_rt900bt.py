# An RT-900 BT for the time of an update, on a pseudo terminal, after docs/hardware.md of MIKA-RT-900-BT. loader_rt900bt.py file.anc.plain namefile
# It starts normally and answers what it is. "update" in the file namefile.do switches it off and on with both keys held, "on" without a key.
# The start of the firmware goes first and comes last: without it, the radio starts its loader, which calls and waits for the file.
# SAME=1: has this firmware already. NOISE=n: every n-th packet is damaged. FAST=n: understands nothing above that speed. OFF=n: power off at the n-th piece written.
# LAB=1: the file is a test program, which then reports. LAB=2: it stays silent
# PULL=n: the plug is out for 9 s from the n-th piece. REFUSE=n / NO=n: the loader / the update mode refuses the file with that number. LATE=n: the first n calls get lost
import json, os, pty, random, select, struct, sys, termios, time, tty
from made_anc import crc, keyed
F, NAME = sys.argv[1:3]; U = open(F, 'rb').read(); E = lambda k: int(os.environ.get(k, 0)); SP = {termios.B9600: 9600, termios.B19200: 19200, termios.B38400: 38400, termios.B57600: 57600, termios.B115200: 115200}
m, s = pty.openpty(); tty.setraw(s); os.set_blocking(m, False); rnd = random.Random(3); A, N = [struct.unpack_from('<II', keyed(U[64:144], 0xffff, 80), 8)[k] for k in (0, 1)]; NEW = U[A:A + N]
class Off(Exception): pass
class Do(Exception): pass
flash = bytearray(NEW if E('SAME') else random.Random(9).randbytes(N)); good = True; speed = 9600; dead = 0; count = pieces = late = 0; seen = {}; what = 'normal'; cut = E('OFF'); pull = E('PULL'); ends = []; calls = []
def save(): json.dump({'right': bytes(flash) == NEW, 'starts': good, 'what': what, 'pieces': pieces, 'seen': seen, 'ends': ends, 'speeds': calls}, open(NAME + '.new', 'w')); os.replace(NAME + '.new', NAME + '.out')
def order():
    if os.path.exists(NAME + '.do'): t = open(NAME + '.do').read(); os.remove(NAME + '.do'); raise Do(t)
def hears(): pc = SP.get(termios.tcgetattr(s)[4], 0); return time.time() > dead and pc == speed and not (E('FAST') and speed > E('FAST'))
def send(p):
    global count
    count += 1; b = struct.pack('<BBH', 0xaa, 0x55, len(p)) + p; b += crc(b).to_bytes(2, 'little'); seen[p[0]] = seen.get(p[0], 0) + 1
    if time.time() < dead: return
    if not hears(): b = rnd.randbytes(len(b))
    elif E('NOISE') and count % E('NOISE') == 0: b = bytearray(b); b[rnd.randrange(len(b))] ^= 8
    try: os.write(m, b)
    except OSError: pass
buf = b''
def get(ms):
    global buf
    end = time.time() + ms / 1000
    while True:
        while buf:
            if buf[0] != 0xaa: buf = buf[1:]; continue
            if len(buf) < 4: break
            n = buf[2] | buf[3] << 8
            if buf[1] != 0x55 or n > 600: buf = buf[1:]; continue
            if len(buf) < n + 6: break
            p, ok = buf[4:n + 4], crc(buf[:n + 4]) == int.from_bytes(buf[n + 4:n + 6], 'little'); buf = buf[n + 6:] if ok else buf[1:]
            if ok: return p
        order(); left = end - time.time()
        if left <= 0: return None
        if select.select([m], [], [], min(left, .1))[0]:
            try: d = os.read(m, 4096)
            except OSError: time.sleep(.02); continue
            if hears(): buf += d
def piece(a, n, ms):
    for _ in range(4):
        send(struct.pack('<BII', 2, a, n)); p = get(ms)
        if p and len(p) == n + 9 and p[:9] == struct.pack('<BII', 2, a, n): return p[9:]
def normal():  # what "Check radio" asks
    global speed; speed = 57600; b = b''
    while True:
        order()
        if not select.select([m], [], [], .1)[0]: continue
        try: b += os.read(m, 4096)
        except OSError: time.sleep(.05); continue
        if not hears(): b = b''; continue
        if b'PROGRAMBT80U' in b: b = b''; os.write(m, b'\6')
        elif b == b'F': b = b''; os.write(m, bytes.fromhex('01360180040005200200026001033004'))
        elif b[:5] == b'SEND ' and len(b) >= 25: b = b''; os.write(m, b'\6')
        elif b[:1] == b'E' or len(b) > 64: b = b''
def update():  # UPDATE... on the screen
    global speed; speed = 9600
    while True:
        p = get(500)
        if p == b'\6': send(b'\1')
        elif p and p[0] == 1 and len(p) == 5:
            v = int.from_bytes(p[1:], 'little')
            if v != speed: speed = v; time.sleep(.5); send(p); continue
            if E('NO'): send(bytes([3, E('NO')])); continue
            for a in (0, 512, 1024): piece(a, 512, 5000)
            k, j = (0, 0) if E('LAB') else (160, 32); e = keyed(U[64 + k:144 + k], 0xffff, 80); o = struct.unpack_from('<I', e, 8)[0]; l = U[o + j:o + j + 32]; at, n = struct.unpack_from('<II', l, 4); d = b''
            while len(d) < n:
                q = piece(o + at + len(d), min(512, n - len(d)), 5000)
                if q is None: break
                d += q
            if len(d) == n and crc(d) == int.from_bytes(l[2:4], 'little'): return
            send(bytes([3, 0x83]))
def loader():  # calls at 9600, takes the speed it is told, calls again, writes from the end to the start
    global speed, good, pieces, cut, pull, dead, late
    speed = 9600
    for _ in range(4):
        send(b'\1'); p = get(825)
        if p and p[0] == 1 and len(p) == 5:
            if late < E('LATE'): late += 1; continue
            speed = int.from_bytes(p[1:], 'little'); calls.append(speed); break
    else: time.sleep(.3); return False
    ms = 6000000 // speed + 200
    for _ in range(4):
        send(b'\1'); p = get(ms)
        if p and p[0] == 1: break
    else: return False
    err = 0; head = piece(0, 512, ms)
    if head is None: err = 0x87
    elif E('REFUSE'): err = E('REFUSE')
    else:
        todo = [] if bytes(flash) == NEW and good else list(range(0, N, 512))[::-1]; send(struct.pack('<BI', 4, 512 * len(todo))); get(ms)
        if todo: good = False; flash[:4096] = b'\xff' * 4096; time.sleep(.2)
        for a in todo:
            q = piece(A + a, min(512, N - a), ms)
            if q is None: err = 0x87; break
            flash[a:a + len(q)] = q; pieces += 1
            if pieces == cut: cut = 0; raise Off
            if pieces == pull: pull = 0; dead = time.time() + 9
        if not err and bytes(flash) == NEW: good = True
        elif not err: err = 0x88
    for _ in range(4):
        send(bytes([3, err])); p = get(ms)
        if p and p[0] == 3: ends.append(err); break
    speed = 9600; time.sleep(.3); return not err
def program():  # a test program at work: lines of text, and an answer to each ping
    global speed; speed = 9600; heard = 0; time.sleep(.3)
    if E('LAB') == 2:
        while True: get(500)
    for t in ('MIKA test 7', 'memory chip EF4018'): send(b'M' + t.encode())
    while True:
        p = get(1000)
        if p == b'MP': heard += 1; send(b'M' + f'Computer heard: {heard}'.encode())
open(NAME, 'w').write(os.ttyname(s)); save()
while True:
    try:
        if what == 'update': update(); what = 'program' if E('LAB') else 'loader'
        elif what == 'program': program()
        elif what == 'loader' or not good:
            what = 'loader'
            if loader(): what = 'normal'
        else: save(); normal()
        save()
    except Off: what = 'off'; save(); time.sleep(1); buf = b''; what = 'loader'
    except Do as e: buf = b''; termios.tcflush(m, termios.TCIFLUSH); what = 'update' if str(e) == 'update' and good else 'normal'; time.sleep(.5); save()
