# The Firmware page of the TD-H8: TIDRADIO's file and the MIKA test version, through its buttons, on a simulated loader with faults; what must be refused; the full backup before.
# tdh8_fw.py tdh8.img H8_230923.BIN MIKA_test.bin; the maker's file is only read here, and nothing of it is kept
import atexit, hashlib, http.server, os, shutil, signal, subprocess, sys, threading, time
from playwright.sync_api import sync_playwright
H = os.path.dirname(os.path.abspath(__file__)); C = os.path.dirname(H); IMG, BIN, MIKA = [os.path.abspath(x) for x in sys.argv[1:4]]; T = '/tmp/tdh8f'; shutil.rmtree(T, ignore_errors=True); os.makedirs(T + '/store'); os.makedirs(T + '/web/firmware'); os.chdir(T)
rd = lambda f: open(f, 'rb').read(); a = rd(IMG)[:0x1f08]; bad = 0; tid, mika = rd(BIN), rd(MIKA)
def ok(t, c, x=''): global bad; bad += not c; print('ok  ' if c else 'BAD ', t, '' if c else repr(x)[:900], flush=True)
def radio(n, **env):
    open(n, 'wb').write(a); L = subprocess.Popen([sys.executable, H + '/radio_tdh8.py', n, n + '.pty'], env={**os.environ, **env})
    while not os.path.exists(n + '.pty') or not rd(n + '.pty'): time.sleep(.05)
    return L, open(n + '.pty').read()
R = {k: radio(k, **e) for k, e in {'good': {}, 'lost': {'NOANS': '37', 'LATE': '2'}, 'spoil': {'SPOIL': '29'}, 'both': {'NOANS': '41', 'SPOIL': '23'}, 'dies': {'STOPAT': '700'}, 'zero': {'STOPAT': '1'}, 'last': {'NOANS': str((len(mika) + 31) // 32)}, 'never': {}, 'mika': {'DEAF': '99999'}, 'h3': {'HELLO': '5c'}}.items()}
F = 'MIKA_v0.1_TD-H8-test.bin'; open('web/firmware/' + F, 'wb').write(mika); open('web/firmware/latest.txt', 'w').write(f'KITSUNE-FIRMWARE 1\nfw tdh8test {F} {len(mika)} {hashlib.sha256(mika).hexdigest()} 2.97 MIKA v0.1\nnote tdh8test Receives only\n')
W = http.server.ThreadingHTTPServer(('127.0.0.1', 0), type('Q', (http.server.SimpleHTTPRequestHandler,), {'__init__': lambda s, *x, **k: http.server.SimpleHTTPRequestHandler.__init__(s, *x, directory=T + '/web', **k), 'log_message': lambda *x: None})); threading.Thread(target=W.serve_forever, daemon=True).start()
S = subprocess.Popen(['perl', C + '/server.pl'], env={**os.environ, 'KITSUNE_NO_OPEN': '1', 'KITSUNE_PORTS': ':'.join(p for _, p in R.values()), 'KITSUNE_STORE': T + '/store', 'KITSUNE_UPDATES': T + '/upd', 'KITSUNE_FROM': f'http://127.0.0.1:{W.server_port}/'}, stdout=subprocess.PIPE, text=True); url = S.stdout.readline().strip()
atexit.register(lambda: (S.kill(), [L.kill() for L, _ in R.values()]))
with sync_playwright() as P:
    b = P.chromium.launch(executable_path='/usr/bin/google-chrome'); pg = b.new_page(viewport={'width': 1240, 'height': 1000}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.goto(url); pg.select_option('#radio', 'tdh8'); pg.click('nav >> text=Firmware'); pg.wait_for_timeout(1800); pg.screenshot(path='fw.png', full_page=True)
    dlg = lambda: pg.inner_text('#dlg'); press = lambda t: pg.click(f'dialog >> text=/^{t}$/'); title = lambda t, s=60: pg.wait_for_function('t=>document.querySelector("#dt").textContent.startsWith(t)&&document.querySelector("#dlg").open', arg=t, timeout=s * 1000)
    def pick(k): pg.locator('#dx select').select_option(R[k][1])
    def maker(f, n='H8_230923.BIN'):
        with pg.expect_file_chooser() as c: pg.click('text=Choose TIDRADIO’s file…')
        c.value.set_files({'name': n, 'mimeType': 'application/octet-stream', 'buffer': f}); pg.wait_for_timeout(500)
    def go(k, dead=False, key=True, name=''):   # from the question about the radio to the end
        pg.wait_for_function('()=>/^(Check the radio|Install )/.test(document.querySelector("#dt").textContent)'); known = pg.inner_text('#dt').startswith('Install')   # after an install that broke off the radio is still known
        if not known: pick(k)
        if known: pass
        elif dead: press('MIKA is on it, or it doesn’t start…'); title('Without the check'); press('It is a TD-H8')
        else: press('Continue')
        title('Install ' + name); pick(k); t = dlg(); press('Continue'); time.sleep(.7)
        if key: os.kill(R[k][0].pid, signal.SIGUSR2)
        pg.wait_for_function('()=>/^Finished|didn’t finish/.test(document.querySelector("#dt").textContent)', timeout=200000); r = dlg(); pg.click('#db button.go'); return t, r
    flash = lambda k: rd(k + '.flash'); full = lambda f: f.ljust((len(f) + 31) // 32 * 32, b'\0')
    for f, n, t in ((b'PK\3\4' + bytes(99), 'x.zip', 'Double-click'), (tid[:-1], 'x.bin', 'isn’t TIDRADIO’s version'), (tid[:9000] + b'\0' + tid[9001:], 'x.bin', 'isn’t TIDRADIO’s version'), (mika, 'x.bin', 'isn’t TIDRADIO’s version')): maker(f, n); r = dlg(); ok('refused: ' + t, t in r, r); pg.click('#db button.go')
    maker(tid); ok('the maker’s file is known', 'complete and unchanged' in dlg(), dlg()); press('Go on'); t0 = time.time(); t, r = go('good', name='TIDRADIO'); ok(f'TIDRADIO’s firmware is on the radio, every byte ({time.time() - t0:.0f} s)', flash('good')[:len(full(tid))] == full(tid) and 'is on the radio' in r, r)
    ok('   the loader wasn’t touched', flash('good')[0xf800:] == b'\x11' * 0x800); ok('   says which key', 'flashlight key, not PTT' in t, t); ok('   nothing unexpected on the cable', 'unexpected' not in open('good.log').read())
    def test(): pg.click('text=Get the newest test version…')
    test(); title('First the full backup'); ok('the test version asks for the full backup first', 'step 1' in dlg(), dlg()); press('Go back'); open('store/TD-H8-1 full backup 2026-12-28 19.32.59.bin', 'wb').write(bytes(8192)); pg.reload(); pg.select_option('#radio', 'tdh8'); pg.click('nav >> text=Firmware'); pg.wait_for_timeout(1800); ok('a renamed backup counts, with its date', 'Dec 28, 2026' in pg.inner_text('#bwhole'), pg.inner_text('#bwhole'))
    for k, dead in (('good', True), ('lost', False), ('spoil', False), ('both', False)):
        test(); title('MIKA test'); ok('says what it is: ' + k, 'Receives only' in dlg() and 'replaces TIDRADIO' in dlg(), dlg()); press('Go on'); t, r = go(k, dead, name='MIKA'); ok('MIKA is on the radio, every byte: ' + k, flash(k)[:len(full(mika))] == full(mika) and r.startswith('Finished'), r)
    test(); title('MIKA test'); press('Go on'); t, r = go('last', name='MIKA'); ok('only the last answer lost: says so', flash('last')[:len(full(mika))] == full(mika) and 'didn’t confirm the last block' in r, r)
    test(); title('MIKA test'); press('Go on'); t, r = go('dies', name='MIKA'); ok('broken off: how far, and that it can be repaired', 'block 701 of' in r and 'can be repaired' in r and '\\n' not in r, r)
    maker(tid); press('Go on'); t, r = go('dies', True, name='TIDRADIO'); ok('   and it is repaired with TIDRADIO’s file', flash('dies')[:len(full(tid))] == full(tid), r)
    pg.evaluate('saw=null'); maker(tid); press('Go on'); title('Check the radio'); pick('mika'); press('Continue'); title('No radio answered', 90); r = dlg(); ok('a radio with MIKA on it doesn’t answer: the way on is offered there', 'that is normal' in r, r); press('MIKA is on it, or it doesn’t start…'); title('Without the check'); press('It is a TD-H8'); title('Install TIDRADIO'); pick('mika'); press('Continue'); time.sleep(.7); os.kill(R['mika'][0].pid, signal.SIGUSR2); title('Finished', 120); ok('   and TIDRADIO’s firmware is back', flash('mika')[:len(full(tid))] == full(tid), dlg()); pg.click('#db button.go')
    test(); title('MIKA test'); press('Go on'); t, r = go('never', key=False, name='MIKA'); ok('no update mode: nothing changed', 'Nothing was changed' in r and not os.path.exists('never.flash'), r)
    test(); title('MIKA test'); press('Go on') if pg.evaluate('saw=null') is None else 0; title('Check the radio'); pick('h3'); press('Continue'); pg.wait_for_function('()=>/Another radio|No radio answered/.test(document.querySelector("#dt").textContent)', timeout=60000); ok('a TD-H3 isn’t installed on', not os.path.exists('h3.flash'), dlg()); pg.click('#db button:first-child')
    ok('no page errors', not errs, errs)
print('all good' if not bad else f'{bad} BAD'); sys.exit(bad)
