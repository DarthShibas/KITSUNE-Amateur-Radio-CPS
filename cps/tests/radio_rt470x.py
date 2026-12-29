# An RT-470X on a pseudo terminal, after what is published about its cable. radio_rt470x.py memory.img namefile
# IDENT: its answer to F, in hex. DEAF=n: doesn't answer the first n times. BOOT: seconds it is gone after E. CUT=n: stops answering at the nth block written, once.
# LOSE=1: confirms one block and forgets it. FIRST=1: refuses the first block, once
import os, pty, select, sys, termios, time, tty
F, NAME = sys.argv[1:3]; img = bytearray(open(F, 'rb').read()[:0xb300]); E = lambda k, d='0': os.environ.get(k, d); HI = b'PROGRAMJC81U'; ID = bytes.fromhex(E('IDENT', '000000200020cc04'))
OK = [*range(0, 0x2000, 64), 0x8000, 0x9000, *range(0xa000, 0xa140, 64), *range(0xb000, 0xb300, 64)]
m, s = pty.openpty(); tty.setraw(s); log = open(F + '.log', 'w'); buf = b''; on = 0; deaf = int(E('DEAF')); cut = int(E('CUT')); lose = int(E('LOSE')); first = int(E('FIRST')); n = 0; last = -1; open(NAME, 'w').write(os.ttyname(s))
def say(t): log.write(t + '\n'); log.flush()
def end():
    global on, n, last, buf
    if n: open(F + '.out', 'wb').write(img); say('written %d' % n)
    on = n = 0; last = -1; time.sleep(float(E('BOOT', '0.5'))); termios.tcflush(m, termios.TCIFLUSH); buf = b''
while True:
    if not select.select([m], [], [], 1)[0]: continue
    try: buf += os.read(m, 4096)
    except OSError: continue
    while buf:
        if on == 0 or buf[:1] == b'P':
            i = buf.find(HI)
            if i < 0:
                if len(buf) > 64: buf = b''
                break
            buf = buf[i + 12:]
            if deaf: deaf -= 1; say('deaf'); continue
            if termios.tcgetattr(s)[4] != termios.B57600: say('wrong speed'); continue
            on = 1; os.write(m, b'\x06')
        elif buf[:1] == b'E': buf = buf[1:]; say('end'); end()
        elif on == 1 and buf[:1] == b'F': buf = buf[1:]; on = 2; os.write(m, ID); say('hello')
        elif on == 2 and buf[:1] == b'R':
            if len(buf) < 4: break
            a, k = buf[1] << 8 | buf[2], buf[3]; h = buf[:4]; buf = buf[4:]
            if k == 64 and not a % 64 and a < 0xb300: os.write(m, h + img[a:a + 64])
            else: say('bad read %x' % a)
        elif on == 2 and buf[:1] == b'W':
            if len(buf) < 68: break
            a = buf[1] << 8 | buf[2]; k = buf[3]; d = buf[4:68]; buf = buf[68:]
            if a not in OK or k != 64: say('bad write %x' % a); continue
            if a <= last: say('out of order %x' % a)
            last = a
            if first: first = 0; say('refused'); os.write(m, b'\x15'); on = 0; continue
            if cut and n + 1 == cut: cut = 0; say('cut'); end(); continue
            n += 1
            if lose and a == 64: lose = 0
            else: img[a:a + 64] = d
            os.write(m, b'\x06')
        else: say('unexpected ' + buf[:4].hex() + ' in state %d' % on); buf = b''
