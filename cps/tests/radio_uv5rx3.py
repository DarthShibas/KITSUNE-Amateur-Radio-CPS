# A UV-5RX3 on a pseudo terminal, after what CHIRP's UV-5R driver and its maker's program do on the cable. radio_uv5rx3.py memory.img namefile
# DEAF=n: doesn't answer the first n times. CUT=n: stops answering at the nth block written, once. FW: another firmware. LONG=1: 12 bytes of answer.
# ACK=late: its 06 after a block comes only with the next command, as CHIRP and the maker's program would both allow. GAP=ms: gives up on the seven
# bytes at the start when they come further apart than that.
# REBOOT=s: starts again when it is left alone for half a second after a write, and hears nothing for so long.
# MENU=1: after a write it puts the step, power, width, tones, shift and band of the channel in use into its settings, which are numbered like its menu,
# and marks 70 cm channels. KEEPS=n: byte n goes back to what it was after every write.
# FLASH=1: as the newer ones behave (seen on a real one, and by others in CHIRP's issue 10505): what is written is stored only when the session ends, and only if the
# whole main block came in order. A read in the same session loses it, a part of the upper block wipes the rest of that, and after a long read nothing is taken.
# DROP=1: loses the byte at 0x1fcf when 64 bytes are read there, as newer ones do. LOSE=1: forgets one block. SHORT=n: the connection ends after n blocks, once.
import os, pty, select, sys, termios, time, tty
F, NAME = sys.argv[1:3]; d = bytearray(open(F, 'rb').read()[:0x1948]); E = lambda k, v='0': os.environ.get(k, v)
mem = bytearray(b'\xff' * 0x2000); mem[:0x1800] = d[8:0x1808]; mem[0x1ec0:0x2000] = d[0x1808:0x1948]; head = bytes(d[:8])
if E('FW', ''): mem[0x1ef0:0x1efe] = E('FW').encode().ljust(14, b'\xff')
if E('LONG') == '1': head = bytes([head[0], 1, 1, head[1], 1, head[2], 1]) + head[3:]
HI = bytes.fromhex('50bbff20120725'); m, s = pty.openpty(); tty.setraw(s); log = open(F + '.log', 'w'); buf = b''; on = 0; n = k = 0; before = False
deaf, cut, lose, short = (int(E(x)) for x in ('DEAF', 'CUT', 'LOSE', 'SHORT')); open(NAME, 'w').write(os.ttyname(s))
owed = b''; came = told = 0; gap = int(E('GAP')) / 1000; late = E('ACK', '') == 'late'
def say(t): log.write(t + '\n'); log.flush()
was = {int(k, 0): mem[int(k, 0)] for k in E('KEEPS', '').split(',') if k}
def own():
    if E('MENU') == '1':
        for k in (1, 2, 5, 10, 11, 12, 13, 15, 17, 25, 26, 27, 28, 33, 40, 41): mem[0xe20 + k] = (mem[0xe20 + k] + 1) & 15
        for i in range(128):
            if mem[16 * i] != 255 and mem[16 * i + 3] >= 0x40: mem[16 * i + 12] |= 16
    for k, v in was.items(): mem[k] = v
    out()
FL = E('FLASH') == '1'; stage = []; reads = 0; MAIN = [x for x in range(0, 0x1800, 16) if x not in (0xcf0, 0xdf0)]; UPPER = list(range(0x1ec0, 0x2000, 16))
def store():
    global stage
    if not stage: return
    a = [x for x, _ in stage]; m1 = [x for x in a if x < 0x1800]; u = [x for x in a if x >= 0x1800]
    if u and u != UPPER: say('upper block wiped'); mem[0x1f00:0x1fc0] = b'\xff' * 0xc0
    if m1 != MAIN: say('not stored: only a part came')
    else:
        for x, y in stage: mem[x:x + 16] = y
        say('stored %d' % len(stage))
    stage = []; out()
def out(): open(F + '.out', 'wb').write(bytes(d[:8]) + mem[:0x1800] + mem[0x1ec0:])
while True:
    wrote = (E('REBOOT') != '0' or E('MENU') == '1' or was) and n > told
    if not select.select([m], [], [], 2.2 if FL else .5 if wrote else 3)[0]:
        store(); reads = 0; on = 0; buf = b''
        if wrote: own(); told = n; say('starts again'); time.sleep(int(E('REBOOT'))); termios.tcflush(m, termios.TCIOFLUSH); termios.tcflush(s, termios.TCIFLUSH)
        continue  # left alone, it goes back to being a radio
    if gap and on == 0 and buf and time.time() - came > gap: say('too slow'); buf = b''
    came = time.time()
    try: buf += os.read(m, 4096)
    except OSError: continue
    while buf:
        if on == 0 or buf[:1] == HI[:1]:
            i = buf.find(HI)
            if i < 0:
                if len(buf) > 64: buf = b''
                break
            buf = buf[i + 7:]
            if deaf: deaf -= 1; say('deaf'); continue
            if termios.tcgetattr(s)[4] != termios.B9600: say('wrong speed'); continue
            on = 1; before = False; os.write(m, b'\x06')
        elif on == 1 and buf[:1] == b'\x02': buf = buf[1:]; on = 2; os.write(m, head)
        elif on == 2 and buf[:1] == b'\x06': buf = buf[1:]; on = 3; owed = b''; os.write(m, b'\x06')
        elif on == 4 and buf[:1] == b'\x06':
            buf = buf[1:]; on = 3
            if late: owed = b'\x06'
            else: os.write(m, b'\x06')
        elif on == 3 and buf[:1] == b'S':
            if len(buf) < 4: break
            a, q = buf[1] << 8 | buf[2], buf[3]; h = buf[1:4]; buf = buf[4:]; k += 1
            if short and k == short: short = 0; on = 0; say('gone'); continue
            if a + q > 0x2000 or q not in (16, 64) or a % q: say('bad read %x %x' % (a, q)); continue
            if stage: say('read before it was stored: lost'); stage = []
            reads += 1; r = bytearray(mem[a:a + q])
            if a >= 0x1ec0 and not before: say('upper block read first'); r = bytearray(b'\x55' * q)
            if a < 0x1ec0: before = True
            if E('DROP') == '1' and a == 0x1fc0 and q == 64: r = r[:15] + b'\xff' + r[16:63] + b'\x80'
            os.write(m, owed + b'X' + h + r); owed = b''; on = 4
        elif on == 3 and buf[:1] == b'X':
            if len(buf) < 20: break
            a = buf[1] << 8 | buf[2]; q = buf[3]; x = buf[4:20]; buf = buf[20:]; n += 1
            if FL and reads > 8: say('takes nothing after a long read'); continue
            if q != 16 or a % 16 or not (a < 0x1800 and a not in (0xcf0, 0xdf0) or a in UPPER): say('bad write %x' % a); continue
            if cut and n == cut: cut = 0; say('cut'); on = 0; continue
            if lose and n == 2: lose = 0
            elif FL: stage.append((a, x))
            else: mem[a:a + 16] = x
            say('wrote %x' % a); os.write(m, owed + b'\x06'); owed = b''; out()
        else: say('unexpected ' + buf[:4].hex() + ' in state %d' % on); buf = b''
