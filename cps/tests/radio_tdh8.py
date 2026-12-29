# A TD-H8 on a pseudo terminal, after what CHIRP's driver expects and what is published about its cable. radio_tdh8.py memory.img namefile
# memory.img: a CHIRP file; its first 8 bytes are the answer. Behind 0x1f00 comes a made-up power table.
# NAME: another answer. HELLO=3c or 5c: a third-generation TD-H8, or a TD-H3. DEAF=n: silent the first n times. BOOT=s: after E it restarts and is away for s seconds.
# MUTE=1: deaf after a restart until it is switched off and on (SIGUSR1). CUT=n: stops at the nth block written, once. LOSE=n: doesn't confirm the nth, once. BAD=n: every nth block read has a wrong byte.
# LAST=hex: gives nothing away from that address on. CAL=0: a power table without the mark. EAT=1: changes a channel when it restarts after a write
# SIGUSR2 switches it on with the flashlight key held: the maker's loader, after what is published about it. LATE=n: takes the nth greeting only. NOANS=n: every nth answer gets lost.
# SPOIL=n: every nth block arrives damaged. STOPAT=n: dies at block n, once. What is in the program memory goes to memory.img.flash; it begins as 0x11, as if a firmware were there
import os, pty, select, signal, sys, time, tty
F, NAME = sys.argv[1:3]; E = lambda k, d='0': os.environ.get(k, d); f = open(F, 'rb').read()[:0x1f08]
who = E('NAME', '').encode() or f[:8]; hello = bytes([0x50, 0x56, 0x4f, 0x4a, 0x48, int(E('HELLO', '1c'), 16), 0x14]); mem = bytearray(f[8:]) + bytearray(b'\xff' * 0x100)
mem[0x1f50:0x1f80] = bytes([31 + i for i in range(14)] + [0, 0] + [110 + i for i in range(14)] + [0, 0] + [255] * 16); mem[0x1ff0:0x1ff2] = b'\x85\x58' if E('CAL', '1') == '1' else b'\xff\xff'
deaf, mute, cut, lose, wrong = (int(E(k)) for k in ('DEAF', 'MUTE', 'CUT', 'LOSE', 'BAD')); boot = float(E('BOOT', '1')); last = int(E('LAST', '2000'), 16); away = 0; muted = False; state = 0; wrote = False; n = reads = 0; buf = b''
def power(*_): global muted, away, state, buf; muted = False; state = 0; buf = b''; away = time.time() + .5; say('off and on')
signal.signal(signal.SIGUSR1, power); m, s = pty.openpty(); tty.setraw(s); log = open(F + '.log', 'w')
def say(t): log.write(t + '\n'); log.flush()
late, noans, spoil, stopat = (int(E(k)) for k in ('LATE', 'NOANS', 'SPOIL', 'STOPAT')); rom = bytearray(b'\x11' * 0x10000); load = False
def held(*_): global load; load = True
signal.signal(signal.SIGUSR2, held)
def dump(): open(F + '.flash', 'wb').write(rom)
def loader():
    global load, late, stopat; load = False; b = b''; want = 0; seen = ans = 0; say('loader')
    for _ in range(300):    # A5 until it is greeted; after 300 it starts the firmware
        os.write(m, b'\xa5')
        if select.select([m], [], [], .02)[0]: b += os.read(m, 4096)
        i = b.find(b'\xa0\xee\x74\x71\x07\x74' + b'\x55' * 30)
        if i >= 0:
            if late: late -= 1; b = b''; say('greeting lost'); continue
            break
    else: say('left'); return
    rom[:0xf800] = b'\xff' * 0xf800; dump(); say('wiped'); time.sleep(1.8)
    while select.select([m], [], [], 0)[0]: os.read(m, 4096)   # what came meanwhile is lost
    b = b''
    while not load:
        if not select.select([m], [], [], .06)[0]: b = b''; continue   # a part of a packet is dropped
        b += os.read(m, 4096)
        while len(b) >= 36:
            q, b = b[:36], b[36:]; k = q[1] << 8 | q[2]; seen += 1
            if q[0] not in (0xa1, 0xa2): say('unexpected %02x' % q[0]); continue
            if stopat and k == stopat: stopat = 0; say('died'); return
            if spoil and seen % spoil == 0: continue
            if sum(q[4:]) & 255 != q[3] or k != want: continue
            rom[k * 32:k * 32 + 32] = q[4:]; want += 1; ans += 1
            if not (noans and ans % noans == 0): os.write(m, b'\xa3')
            if q[0] == 0xa2: dump(); say('started %d' % want); return
open(F + '.start', 'wb').write(mem); open(NAME, 'w').write(os.ttyname(s))
while True:
    if load: loader(); buf = b''; state = 0; continue
    try:
        if not select.select([m], [], [], .2)[0]: continue
    except InterruptedError: continue
    try: buf += os.read(m, 4096)
    except OSError: continue
    if time.time() < away or muted: buf = b''; continue
    while buf:
        if state < 2:
            if state == 1 and buf[:1] == b'\x02': buf = buf[1:]; os.write(m, who); continue
            if state == 1 and buf[:1] == b'\x06': buf = buf[1:]; state = 2; os.write(m, b'\x06'); say('in'); continue
            if hello.startswith(buf[:7]) and len(buf) < 7: break
            if buf[:7] == hello:
                buf = buf[7:]
                if deaf: deaf -= 1; say('deaf'); continue
                state = 1; os.write(m, b'\x06'); continue
            buf = buf[1:]; continue
        c = buf[:1]
        if c == b'E':
            buf = b''; state = 0; os.write(m, b'\x06'); say('E'); away = time.time() + boot; muted = bool(mute)
            if wrote and E('EAT') == '1': mem[0x1e] ^= 0x20
            open(F + '.out', 'wb').write(mem); wrote = False; continue
        if c in b'RW' and c:
            k = 4 if c == b'R' else 37
            if len(buf) < k: break
            p, buf = buf[:k], buf[k:]; a = p[1] << 8 | p[2]
            if p[3] != 32 or a % 32 or a + 32 > 0x2000: say('bad address %x' % a); continue
            if c == b'R':
                if a >= last: say('refused %x' % a); continue
                d = bytearray(mem[a:a + 32]); q = sum(d) & 255; reads += 1
                if wrong and reads % wrong == 0: d[3] ^= 1
                os.write(m, b'W' + p[1:4] + d + bytes([q]))
            else:
                n += 1
                if sum(p[4:36]) & 255 != p[36]: say('wrong sum'); continue
                if cut and n == cut: cut = 0; muted = True; say('cut'); break
                mem[a:a + 32] = p[4:36]; wrote = True; say('write %04x' % a)
                if lose and n == lose: lose = 0; say('lost'); continue
                os.write(m, b'\x06')
            continue
        if buf[:7] == hello: buf = buf[7:]; state = 1; os.write(m, b'\x06'); continue   # greeted again in the middle
        say('unexpected %s' % buf[:4].hex()); buf = b''
