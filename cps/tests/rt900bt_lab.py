# A test program on an RT-900 BT, from the Firmware page: from the list on GitHub to what the radio reports, and what can go wrong. rt900bt_lab.py
# With a made-up program and a simulated radio (loader_rt900bt.py)
import atexit, functools, hashlib, http.server, json, os, shutil, struct, subprocess, sys, threading, time
from playwright.sync_api import sync_playwright
H = os.path.dirname(os.path.abspath(__file__)); C = os.path.dirname(H); T = '/tmp/t900lab'; shutil.rmtree(T, ignore_errors=True); os.makedirs(T + '/feed/firmware'); os.chdir(T); sys.path.insert(0, H); bad = 0
from made_anc import crc, keyed
def ok(t, c, x=''): global bad; bad += not c; print('ok  ' if c else 'BAD ', t, '' if c else repr(x)[:900], flush=True)
head = lambda b: crc(b).to_bytes(2, 'little') + b
def make(title='MIKA test 7 for the RT-900 BT', name='uart_user.bin', extra=()):
    ld = bytes(i * 7 & 255 for i in range(3000)); o = head(struct.pack('<HIIBBH16s', crc(ld), 32, len(ld), 0x41, 0, 1, name.encode())) + ld; pos = 0x400; body = b''; ents = b''; parts = [('ota.bin', o), ('mika.txt', title.encode() + b'\n'), *extra]
    for i, (n, b) in enumerate(parts): ents += keyed(head(struct.pack('<HIIII', i, crc(b), pos, len(b), len(b)).ljust(62, b'\0') + n.encode().ljust(16, b'\0')), 0xffff, 80); b = b.ljust(-(-len(b) // 32) * 32, b'\xff'); body += b; pos += len(b)
    return (keyed(head(struct.pack('<HIHHI', 0, pos, len(parts), 4, 512) + b'AC695X'.ljust(48, b'\0')), 0xffff, 64) + ents).ljust(0x400, b'\xff') + body
F = make(); open('fw.plain', 'wb').write(F); run = []; atexit.register(lambda: [p.kill() for p in run]); D = T + '/feed/firmware/'
def feed(b, cps='2.1', announce=True):
    n = 'MIKA_v0.7_RT-900-BT-test.bin'; open(D + n, 'wb').write(b); open(D + 'latest.txt', 'w').write('KITSUNE-FIRMWARE 1\n' + (f'fw rt900bttest {n} {len(b)} {hashlib.sha256(b).hexdigest()} {cps} MIKA v0.7\nnote rt900bttest Shows the keys\n' if announce else f'fw rt4d x.bin 5000 {"0" * 64} 2.1 KITSUNE v2.28\n'))
class S(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
w = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(S, directory=T + '/feed')); threading.Thread(target=w.serve_forever, daemon=True).start()
def radio(name, **env):
    p = subprocess.Popen([sys.executable, H + '/loader_rt900bt.py', 'fw.plain', name], env={**os.environ, 'SAME': '1', **{k: str(v) for k, v in env.items()}}); run.append(p)
    while not os.path.exists(name) or not open(name).read(): time.sleep(.05)
    return open(name).read()
R = {'good': radio('good', LAB=1), 'mute': radio('mute', LAB=2), 'no': radio('no', NO=0x86)}
def do(n, t): open(n + '.tmp', 'w').write(t); os.replace(n + '.tmp', n + '.do'); time.sleep(1.2)
S = subprocess.Popen(['perl', C + '/server.pl'], env={**os.environ, 'KITSUNE_NO_OPEN': '1', 'KITSUNE_PORTS': ':'.join(R.values()), 'KITSUNE_STORE': T + '/store', 'KITSUNE_UPDATES': T + '/upd', 'KITSUNE_FROM': f'http://127.0.0.1:{w.server_port}'}, stdout=subprocess.PIPE, text=True); run.append(S); url = S.stdout.readline().strip()
with sync_playwright() as P:
    b = P.chromium.launch(executable_path='/usr/bin/google-chrome'); pg = b.new_page(viewport={'width': 1240, 'height': 900}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.goto(url); pg.select_option('#radio', 'rt900bt'); pg.click('nav >> text=Firmware')
    btn = lambda t: pg.click(f'#db button:has-text("{t}")'); msg = lambda: pg.inner_text('#dt') + ' | ' + pg.inner_text('#dmsg')
    def until(f, s=60):
        t = time.time()
        while not f():
            assert time.time() - t < s, msg()
            pg.wait_for_timeout(50)
    title = lambda t: until(lambda: pg.inner_text('#dt').startswith(t))
    def get(): pg.click('main button:has-text("Get the newest test program…")'); pg.wait_for_selector('#db button.go', timeout=20000); return msg()
    def close(): pg.click('#db button.go'); pg.wait_for_selector('#dlg', state='hidden')
    feed(F, announce=False); r = get(); ok('no test program at the moment: says so', 'no test program' in r, r); close()
    for n, x in {'damaged': F[:0x600] + bytes([F[0x600] ^ 1]) + F[0x601:], 'with an image of a firmware in it': make(extra=[('flash.bin', b'x' * 5000)]), 'for another radio': make('MIKA test 7 for the RT-890'), 'an ordinary firmware': bytes(9000)}.items(): feed(x); r = get(); ok(f'{n}: refused', 'isn’t a test program' in r, r); close()
    feed(F, '95.0'); r = get(); ok('for a newer program: says so', 'needs KITSUNE CPS 95.0' in r, r); close(); feed(F)
    def start(n, order='update'):
        r = get(); btn('Go on'); pg.wait_for_timeout(200)
        if pg.inner_text('#dt') == 'Check the radio': pg.locator('#dx select').select_option(R[n]); btn('Continue')
        title('Start'); h = msg(); do(n, order) if order else None; pg.locator('#dx select').select_option(R[n]); btn('Continue'); return r, h
    r, h = start('good'); ok('names it and says what is new', 'MIKA test 7 for the RT-900 BT' in r and 'Shows the keys' in r, r); ok('says which keys', 'Hold both keys under PTT' in h and 'UPDATE' in h, h)
    title('What the radio says'); box = lambda: pg.input_value('#dx textarea'); until(lambda: 'Computer heard: 3' in box()); t = box(); ok('shows every line, with the time', all(x in t for x in ('MIKA test 7 for the RT-900 BT\n', '0.0  MIKA test 7\n', 'memory chip EF4018', 'Computer heard: 1')), t); pg.screenshot(path='says.png')
    pg.evaluate("navigator.clipboard.writeText=async t=>{window.got=t}"); ok('and what to do', 'Shows the keys' in msg() and 'choose Copy' in msg(), msg()); btn('Copy'); pg.wait_for_timeout(200); ok('Copy takes all of it', 'memory chip EF4018' in pg.evaluate('got') and pg.locator('#db button:has-text("Copied")').count() == 1); btn('Done'); title('Finished'); ok('says how to get Radtel’s firmware back', 'Switch the radio off and on' in msg(), msg()); close()
    start('mute'); until(lambda: pg.inner_text('#dt').endswith('didn’t finish')); ok('a program that stays silent', 'nothing was heard from it' in msg() and 'Radtel’s firmware is still there' in msg(), msg()); close()
    start('no'); until(lambda: pg.inner_text('#dt').endswith('didn’t finish')); ok('the update mode refuses it', 'refused this program (number 134)' in msg(), msg()); close()
    do('no', 'on'); pg.evaluate('saw=null'); start('no', None); until(lambda: pg.inner_text('#dt').endswith('didn’t finish')); ok('a radio that isn’t in its update mode', 'No radio in its update mode' in msg(), msg()); close()
    ok('no page errors', not errs, errs)
print('all good' if not bad else f'{bad} BAD'); sys.exit(bad)
