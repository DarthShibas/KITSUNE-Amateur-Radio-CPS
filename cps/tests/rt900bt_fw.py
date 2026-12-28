# Radtel's firmware on an RT-900 BT, from the Firmware page: what files it takes, the whole way with the check, and faults on the way. rt900bt_fw.py
# With a made-up file (made_anc.py) and a simulated radio (loader_rt900bt.py)
import atexit, glob, json, os, shutil, subprocess, sys, time
from playwright.sync_api import sync_playwright
H = os.path.dirname(os.path.abspath(__file__)); C = os.path.dirname(H); T = '/tmp/t900fw'; shutil.rmtree(T, ignore_errors=True); os.makedirs(T); os.chdir(T); sys.path.insert(0, H); bad = 0
import made_anc as M
def ok(t, c, x=''): global bad; bad += not c; print('ok  ' if c else 'BAD ', t, '' if c else repr(x)[:900], flush=True)
F = M.make(); open('fw.anc', 'wb').write(M.letters(F)); open('fw.plain', 'wb').write(F); d = bytearray(M.letters(F)); d[300000] ^= 16; open('damaged.anc', 'wb').write(d); open('short.anc', 'wb').write(M.letters(F)[:-5000])
for n, k in {'other_hw': {'texts': ('PROGRAMBT80U', 'V1.0A', 'V1.20P')}, 'other_key': {'key': 0x1234}, 'other_radio': {'texts': ('PROGRAMXX11U', 'V1.1B', 'V1.20P')}, 'other_chip': {'chip': 'AC690X'}, 'newer': {'texts': ('PROGRAMBT80U', 'V1.1B', 'V1.31P')}}.items(): open(n + '.anc', 'wb').write(M.letters(M.make(**k)))
open('long.anc', 'wb').write(bytes(9000000)); run = []; atexit.register(lambda: [p.kill() for p in run])
def radio(name, **env):
    p = subprocess.Popen([sys.executable, H + '/loader_rt900bt.py', 'fw.plain', name], env={**os.environ, **{k: str(v) for k, v in env.items()}}); run.append(p)
    while not os.path.exists(name) or not open(name).read(): time.sleep(.05)
    return open(name).read()
R = {n: radio(n, **e) for n, e in {'good': {}, 'same': {'SAME': 1}, 'noise': {'NOISE': 25}, 'slow': {'FAST': 19200}, 'off': {'OFF': 300}, 'pull': {'PULL': 500}, 'late': {'LATE': 2}, 'refuse': {'REFUSE': 0x8a}, 'no': {'NO': 1}, 'verify': {}}.items()}
def helper():
    S = subprocess.Popen(['perl', C + '/server.pl'], env={**os.environ, 'KITSUNE_NO_OPEN': '1', 'KITSUNE_PORTS': ':'.join(R.values()), 'KITSUNE_STORE': T + '/store', 'KITSUNE_UPDATES': T + '/upd', 'KITSUNE_FROM': 'http://127.0.0.1:9/'}, stdout=subprocess.PIPE, text=True); run.append(S); return S.stdout.readline().strip()
out = lambda n: json.load(open(n + '.out'))
def do(n, t): open(n + '.tmp', 'w').write(t); os.replace(n + '.tmp', n + '.do'); time.sleep(1.2)
with sync_playwright() as P:
    b = P.chromium.launch(executable_path='/usr/bin/google-chrome'); pg = b.new_page(viewport={'width': 1240, 'height': 1000}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.goto(helper()); pg.select_option('#radio', 'rt900bt'); pg.click('nav >> text=Firmware'); pg.screenshot(path='page.png')
    btn = lambda t: pg.click(f'#db button:has-text("{t}")'); msg = lambda: pg.inner_text('#dt') + ' | ' + pg.inner_text('#dmsg')
    def until(f, s=60):
        t = time.time()
        while not f():
            assert time.time() - t < s, msg()
            pg.wait_for_timeout(50)
    title = lambda t: until(lambda: pg.inner_text('#dt').startswith(t))
    def pick(f):
        with pg.expect_file_chooser() as c: pg.click('main button:has-text("Choose Radtel’s file…")')
        c.value.set_files(f); pg.wait_for_selector('#db button.go', timeout=20000); return msg()
    def cont(n): pg.locator('#dx select').select_option(R[n]); btn('Continue')
    def fin(): until(lambda: any(t in ('Done', 'OK') for t in pg.locator('#db button').all_inner_texts()), 300); r = msg(); pg.click('#db button.go'); return r
    for f, t in {'damaged.anc': 'damaged or not complete', 'short.anc': 'damaged or not complete', 'other_hw.anc': 'for the hardware V1.0A', 'other_key.anc': 'another key', 'other_radio.anc': 'isn’t an update file', 'other_chip.anc': 'isn’t an update file', 'long.anc': 'isn’t an update file', glob.glob(C + '/firmware/*_RT-752.bin')[0]: 'isn’t an update file'}.items(): r = pick(f); ok('refuses ' + os.path.basename(f), t in r, r); btn('OK')
    r = pick('newer.anc'); ok('another version of the same hardware is taken, with a word about it', 'V1.31P' in r and 'made for V1.20P' in r, r); btn('Cancel')
    def whole(n, keys=True):
        r = pick('fw.anc'); assert 'Radtel V1.20P' in r and 'complete' in r, r; btn('Go on')
        title('Check the radio')
        if keys: cont(n); title('Install'); h = msg(); do(n, 'update')
        else: btn('The radio doesn’t start…'); pg.wait_for_timeout(200); btn('It is an RT-900 BT'); pg.wait_for_timeout(300); h = msg()
        pg.screenshot(path=n + '.png'); t = time.time(); cont(n); r = fin(); pg.evaluate('saw=null'); print('     %.0f s' % (time.time() - t)); time.sleep(.6); return h, r
    h, r = whole('good'); o = out('good'); ok('the whole way, with the check first', 'is on the radio' in r and o['right'] and o['starts'] and o['ends'] == [0], (r, o)); ok('says which keys', 'Hold both keys under PTT' in h and 'UPDATE' in h, h); ok('fast once the loader works', o['speeds'] == [57600], o)
    h, r = whole('good'); ok('again: nothing to write', 'exactly this firmware already' in r and out('good')['right'], r)
    h, r = whole('same'); ok('the same version on the radio', 'exactly this firmware already' in r and out('same')['pieces'] == 0, (r, out('same')))
    for n, t in {'noise': 'a cable with faults', 'slow': 'a cable that is only good for 19200', 'off': 'the power fails and comes back', 'pull': 'the plug is out for 9 seconds', 'late': 'the first calls get lost'}.items():
        if n == 'slow': do(n, 'update')  # the check needs 57600, like the channels
        h, r = whole(n, keys=n != 'slow'); o = out(n); ok(t, 'is on the radio' in r and o['right'] and o['starts'], (r, o))
    h, r = whole('refuse'); o = out('refuse'); ok('the loader refuses the file', 'refused this file (number 138)' in r and 'can be repaired' in r and o['pieces'] == 0, (r, o))
    h, r = whole('no'); ok('the update mode refuses it', 'another key than this radio' in r and 'Nothing was changed' in r, r)
    # broken off for good: the page is closed in the middle, then the repair with the radio that doesn't start
    pick('fw.anc'); btn('Go on'); cont('verify'); title('Install'); do('verify', 'update'); cont('verify'); until(lambda: pg.inner_text('#dmsg').startswith('Writing, 1')); ok('no way to stop while it writes', pg.locator('#db button').count() == 0); pg.goto('about:blank'); time.sleep(6)
    o = out('verify'); ok('broken off: the radio doesn’t start, its loader calls', not o['starts'] and o['what'] == 'loader', o); do('verify', 'on'); pg.goto(helper()); pg.select_option('#radio', 'rt900bt'); pg.click('nav >> text=Firmware'); h, r = whole('verify', keys=False); o = out('verify'); ok('and is repaired', 'is on the radio' in r and o['right'] and o['starts'], (r, o)); ok('the repair needs no keys', 'without holding a key' in h, h)
    pick('fw.anc'); btn('Go on'); btn('The radio doesn’t start…'); pg.wait_for_timeout(200); btn('It is an RT-900 BT'); pg.wait_for_timeout(300); cont('good'); r = fin(); ok('a radio that runs normally: nothing happens', 'No radio in its update mode' in r and 'Nothing was changed' in r, r)
    pick('fw.anc'); btn('Go on'); btn('The radio doesn’t start…'); pg.wait_for_timeout(200); btn('It is an RT-900 BT'); pg.wait_for_timeout(300); cont('good'); pg.wait_for_timeout(1500); btn('Cancel'); pg.wait_for_selector('#dlg', state='hidden', timeout=8000); ok('cancel while it looks for the radio', True)
    ok('no page errors', not errs, errs)
print('all good' if not bad else f'{bad} BAD'); sys.exit(bad)
