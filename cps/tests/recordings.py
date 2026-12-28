# RT-752: the Recordings page against the real MIKA in its emulator: calls with a tone are recorded there, read over the cable, played and saved, and the tone
# in the .wav file is measured. One recording goes over the end of the memory, one was deleted, one was broken off. Nothing on the radio may change.
#   recordings.py EMU752 FIXTURE752.py [MIKA.bin]    (both are in MIKA-RT-752: source/emulator, source/tools)
import io, math, os, shutil, struct, subprocess, sys, time, wave, zipfile
from playwright.sync_api import sync_playwright
H = os.path.dirname(os.path.abspath(__file__)); C = os.path.dirname(H); A = [os.path.abspath(x) for x in sys.argv[1:]]; T = '/tmp/recordings'; shutil.rmtree(T, ignore_errors=True); os.makedirs(T); os.chdir(T)
FW = A[2] if len(A) > 2 else next(C + '/firmware/' + f for f in os.listdir(C + '/firmware') if f.endswith('_RT-752.bin')); rd = lambda f: open(f, 'rb').read(); bad = 0
def ok(t, c, x=''): global bad; bad += not c; print('ok  ' if c else 'BAD ', t, '' if c else x, flush=True)
def emu(mcu, spi, tag, script): subprocess.run([A[0], mcu, spi], input=f'adc 8 3050\nbk 1\npins 2\n{script}\nsave {tag}.mcu {tag}.spi\nstat\n', stdout=open(tag + '.txt', 'w'), text=True, check=True)
subprocess.run([sys.executable, A[1], 'mcu.bin', 'spi.bin', FW], check=True)
KEY = dict(zip('4560123789', [(0, 0), (0, 1), (0, 2), (0, 3), (1, 0), (1, 1), (1, 2), (4, 0), (4, 1), (4, 2)])); key = lambda s: ''.join('mat %d %d 90 160\n' % KEY[c] for c in s); MENU, SHUT = 'mat 3 0 90 250\n', 'mat 3 3 900 1500\n'
call = lambda hz, ms: f'tone {hz} 300\nsig 44600000 150 0\nrun {ms}\nsig 0 0 0\nrun 3500\n'	# channel 2 of the made-up memory
emu('mcu.bin', 'spi.bin', 'a', 'run 5000\n' + MENU + key('43') + MENU + SHUT + 'mat 2 2 90 400\n' + call(500, 2000) + call(700, 3000) + call(1100, 9000) + call(900, 4000)
    + MENU + key('44') + 'mat 3 0 90 600\nmat 2 1 90 400\nmat 2 1 90 400\nmat 1 3 90 600\n' + 'mat 3 3 90 400\n' * 3 + SHUT + 'shot a.ppm\nrun 500\ntone 1300 300\nsig 44600000 150 0\nrun 3500\n')	# the 700 Hz one is deleted, the last one goes on while the radio loses its power
s = bytearray(rd('a.spi')); B, N = 0x2C0000, 288; S = [bytes(s[B + 4096 * i:B + 4096 * i + 4096]) for i in range(N)]; used = [i for i in range(N) if S[i][:2] == b'MK']; print('  ', len(used), 'sectors with sound')
long = next(i for i in used if S[i][2:4] == b'\0\0' and any(S[j][4:8] == S[i][4:8] and S[j][2] == 7 for j in used)); by = N - long - 4	# so that the long one goes over the end
for i in range(N): s[B + 4096 * ((i + by) % N):B + 4096 * ((i + by) % N) + 4096] = S[i]
open('b.spi', 'wb').write(s)
def pitch(b):  # the frequency with the most in it, and how much of the sound that is
    w = wave.open(io.BytesIO(b)); assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 8000); n = w.getnframes(); x = struct.unpack(f'<{n}h', w.readframes(n)); y = x[n // 4:n // 4 + 8000]; e = sum(v * v for v in y)
    def part(f): a = sum(v * math.cos(2 * math.pi * f * k / 8000) for k, v in enumerate(y)); c = sum(v * math.sin(2 * math.pi * f * k / 8000) for k, v in enumerate(y)); return 2 * (a * a + c * c) / len(y) / max(e, 1)
    f = max((500, 700, 900, 1100, 1300), key=part); jump = max(abs(p - q) for p, q in zip(x[4000:], x[4001:])); return f, round(part(f), 2), round(n / 8000, 1), jump / max(1, max(map(abs, x[4000:])))
def session(spi, tag, work):
    if os.path.exists('pty.name'): os.remove('pty.name')
    r = subprocess.Popen([A[0], 'a.mcu', spi], stdin=subprocess.PIPE, stdout=open(tag + '.txt', 'w'), text=True); r.stdin.write(f'adc 8 3050\nrun 4000\nidle 5\npty\nrun 3000\nsave {tag}.mcu {tag}.spi\nstat\n'); r.stdin.close()
    while not os.path.exists('pty.name') or not rd('pty.name'): time.sleep(.1)
    v = subprocess.Popen(['perl', C + '/server.pl'], env={**os.environ, 'KITSUNE_NO_OPEN': '1', 'KITSUNE_CHILD': '1', 'KITSUNE_PORTS': open('pty.name').read(), 'KITSUNE_STORE': T + '/store', 'KITSUNE_UPDATES': T + '/u'}, stdout=subprocess.PIPE, text=True); url = v.stdout.readline().strip()
    try:
        with sync_playwright() as P:
            b = P.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--autoplay-policy=no-user-gesture-required']); pg = b.new_page(viewport={'width': 1240, 'height': 800}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.goto(url); pg.select_option('#radio', 'rt752')
            work(pg); ok(tag + ': no errors on the page', not errs, errs); b.close()
        r.wait(120)
    finally: v.kill(); r.kill()
def get(pg): pg.click('nav >> text=/^Recordings$/'); pg.click('text=Get recordings from the radio…'); pg.click('dialog >> text=Continue')
def saved(pg, what):
    with pg.expect_download() as d: what.click()
    d.value.save_as('d'); return d.value.suggested_filename, rd('d')
rows = lambda pg: [r.split('\t')[:3] for r in pg.locator('tbody tr').all_inner_texts()]
def work(pg):
    pg.click('nav >> text=/^Recordings$/'); pg.screenshot(path='empty.png'); get(pg); t = time.time(); pg.wait_for_selector('tbody tr', timeout=300000); L = rows(pg); print('  ', round(time.time() - t), 's', L); pg.screenshot(path='list.png')
    ok('the four that are left, the newest first', len(L) == 4 and all(x[0] == '70 CM' and x[1] == '446.000' for x in L), L)
    W = [saved(pg, pg.locator('tbody tr').nth(i).locator('text=Save')) for i in range(4)]; Q = [pitch(b) for _, b in W]; print('  ', [n for n, _ in W], Q)
    ok('each has its own sound', [q[0] for q in Q] == [1300, 900, 1100, 500] and all(q[1] > .95 for q in Q), Q); ok('as long as the calls were', all(-.3 < q[2] - w < 1 for q, w in zip(Q[1:], (4, 9, 2))) and 1 < Q[0][2] < 4, Q); ok('no cracks where one sector ends and the next begins', all(q[3] < 1.3 for q in Q), Q)
    ok('names of the files', all(n.startswith('RT-752 0') and n.endswith(' 70 CM 446.000 MHz.wav') for n, _ in W) and len({n for n, _ in W}) == 4)
    n, z = saved(pg, pg.locator('text=Save all as a .zip')); Z = zipfile.ZipFile(io.BytesIO(z)); ok('all in a .zip, which is sound', n.endswith('.zip') and Z.testzip() is None and [(i, Z.read(i)) for i in Z.namelist()] == W, n)
    pg.locator('tbody tr').nth(3).locator('text=Play').click(); pg.wait_for_timeout(900); ok('it plays', pg.evaluate("(()=>{const a=document.querySelector('audio');return a&&!a.paused&&a.currentTime>.3&&a.duration>1.5})()"), pg.evaluate("document.querySelector('audio')?.currentTime")); pg.screenshot(path='play.png')
    pg.wait_for_selector('audio', state='detached', timeout=9000); ok('and stops at the end', pg.locator('tbody >> text=Stop').count() == 0)
    pg.locator('tbody tr').nth(2).locator('text=Play').click(); pg.wait_for_timeout(300); pg.locator('tbody tr').nth(1).locator('text=Play').click(); pg.wait_for_timeout(300); ok('another one takes its place', pg.locator('tbody >> text=Stop').count() == 1 and 'Stop' in pg.locator('tbody tr').nth(1).inner_text()); pg.click('tbody >> text=Stop'); ok('Stop', pg.locator('audio').count() == 0)
def cancel(pg):
    pg.evaluate("()=>{const m=document.querySelector('#dmsg'),o=new MutationObserver(()=>{if(m.textContent.startsWith('Recording 2 ')){o.disconnect();document.querySelector('#db button').click()}});o.observe(m,{childList:true})}"); get(pg); pg.wait_for_selector('tbody tr', timeout=60000); L = rows(pg); ok('Cancel keeps the ones that are here', len(L) == 1 and '1 of 4 are here' in pg.inner_text('.page'), L)
def none(pg): get(pg); pg.wait_for_selector('dialog >> text=No recordings on the radio', timeout=300000); pg.click('dialog >> text=OK'); ok('a radio without any says so', pg.locator('tbody tr').count() == 0)
session('b.spi', 'r1', work); a, b = rd('b.spi'), rd('r1.spi'); ok('nothing on the radio has changed', a[B:0x3F0000] == b[B:0x3F0000] and a[0x1000:B] == b[0x1000:B])
session('b.spi', 'r2', cancel); session('spi.bin', 'r3', none); print('failed:', bad); sys.exit(bad > 0)
