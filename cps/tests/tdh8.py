# The TD-H8 in the program: files, editing, every setting, the cable with faults, radios that have to be refused, the full backup with and without the power settings, and
# CHIRP's own driver, if its folder is given. tdh8.py tdh8.img [chirp]; made.py makes the first
import atexit, os, shutil, signal, subprocess, sys, time
from playwright.sync_api import sync_playwright
H = os.path.dirname(os.path.abspath(__file__)); C = os.path.dirname(H); IMG = os.path.abspath(sys.argv[1]); CH = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else ''; T = '/tmp/tdh8t'; shutil.rmtree(T, ignore_errors=True); os.makedirs(T); os.chdir(T)
N = 0x1f08; rd = lambda f: open(f, 'rb').read(); a = rd(IMG)[:N]; bad = 0
def ok(t, c, x=''): global bad; bad += not c; print('ok  ' if c else 'BAD ', t, '' if c else repr(x)[:900], flush=True)
def radio(n, mem, **env):
    open(n, 'wb').write(mem); L = subprocess.Popen([sys.executable, H + '/radio_tdh8.py', n, n + '.pty'], env={**os.environ, **env})
    while not os.path.exists(n + '.pty') or not rd(n + '.pty'): time.sleep(.05)
    return L, open(n + '.pty').read()
gm = bytearray(a); gm[5] = 0x34; gm[0xca8] = 0xca
for i in range(6): gm[0x18 + 16 * i + 14] = gm[0x18 + 16 * i + 14] & 0xcf | 0x10
odd = bytearray(a); odd[0xca8 + 9] = 77
R = {k: radio(k, bytes(m), **e) for k, (m, e) in {'good': (a, {'DEAF': '1'}), 'gmrs': (gm, {}), 'slow': (a, {'BOOT': '9'}), 'mute': (a, {'MUTE': '1'}), 'lose': (a, {'LOSE': '7'}), 'cut': (a, {'CUT': '20'}), 'wrong': (a, {'BAD': '40'}), 'eat': (a, {'EAT': '1'}), 'deny': (a, {'LAST': '1f00'}), 'nocal': (a, {'CAL': '0'}), 'g3': (a, {'HELLO': '3c'}), 'h3': (a, {'HELLO': '5c'}), 'name': (a, {'NAME': 'P99999\xff\xff'[:6] + 'ZZ'}), 'odd': (odd, {}), 'dead': (a, {'DEAF': '999'})}.items()}
S = subprocess.Popen(['perl', C + '/server.pl'], env={**os.environ, 'KITSUNE_NO_OPEN': '1', 'KITSUNE_PORTS': ':'.join(p for _, p in R.values()), 'KITSUNE_STORE': T + '/store', 'KITSUNE_UPDATES': T + '/upd', 'KITSUNE_FROM': 'http://127.0.0.1:9/'}, stdout=subprocess.PIPE, text=True); url = S.stdout.readline().strip()
atexit.register(lambda: (S.kill(), [L.kill() for L, _ in R.values()]))
with sync_playwright() as P:
    b = P.chromium.launch(executable_path='/usr/bin/google-chrome'); pg = b.new_page(viewport={'width': 1240, 'height': 860}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.goto(url); pg.select_option('#radio', 'tdh8')
    img = lambda: bytes(pg.evaluate('Array.from(img)')); now = ['']; asked = [0]; JS = lambda f: [int(x) for x in f]
    def fin():  # the person at the radio: switches it off and on when the program asks for it
        while True:
            pg.wait_for_selector('dialog >> text=/^(Done|OK|Close|Continue)$/', timeout=180000); r = pg.inner_text('#dlg')
            if 'Switch the radio off and on' not in r.split('\n')[0]: pg.click('dialog button.go'); return r
            asked[0] += 1; R[now[0]][0].send_signal(signal.SIGUSR1); time.sleep(.8); pg.click('dialog >> text=/^Continue$/')
    def cable(what, k): now[0] = k; pg.evaluate('dirty=false'); pg.click(what); pg.locator('#dx select').select_option(R[k][1]); pg.click('dialog >> text=Continue')
    READ, WRITE = 'header >> text=Read radio', 'header >> text=Write radio'
    def openf(f):
        pg.evaluate('dirty=false')
        with pg.expect_file_chooser() as c: pg.click('header >> text=Open…')
        c.value.set_files(f); pg.wait_for_timeout(300)
    openf(IMG); ok('opens a file', img() == a)
    d = pg.evaluate("()=>{const s=img.slice();for(const i of all(R.nch,hasCh))setCh(i,getCh(i));const d=[];img.forEach((x,i)=>{if(x!==s[i])d.push(i.toString(16))});img.set(s);return d}"); ok('set what get gave changes nothing', not d, d)
    q = pg.evaluate("l=>l.map(m=>RADIOS.filter(r=>r.parse(new Uint8Array(m))).map(r=>r.id).join())", [JS(rd(IMG)), JS(a), JS(rd('good.start')), JS(b'P31183\xff\xff' + rd('good.start')), JS(bytes(0x2000)), JS(b'\xff' * 0x2000)]); ok('its files and its backup open as a TD-H8’s only; longer ones and empty ones not at all as one', q[:3] == ['tdh8'] * 3 and not any('tdh8' in x for x in q[3:]), q)
    if CH:
        for f, want in (('TIDRADIO_TD-H8', 1), ('TIDRADIO_TD-H8-HAM', 1), ('TIDRADIO_TD-H8-GMRS', 1), ('TIDRADIO_TD-H8-HAM_G3', 0), ('TIDRADIO_TD-H3', 0)):
            m = JS(rd(f'{CH}/tests/images/{f}.img')); r = pg.evaluate("m=>{const q=R.parse(new Uint8Array(m));if(!q)return 0;const k=img;img=q.img;const s=img.slice();const n=all(R.nch,hasCh);for(const i of n)setCh(i,getCh(i));const same=img.every((x,i)=>x===s[i]),c=n.slice(0,3).map(i=>getCh(i));img=k;return[n.length,same,c]}", m); ok(f'CHIRP’s sample {f}: ' + ('opens, and stays the same' if want else 'refused'), bool(r) == bool(want) and (not r or r[0] > 3 and r[1]), r)
    cable(READ, 'good'); pg.wait_for_selector('#dlg', state='hidden', timeout=60000); ok('read exactly', img() == a)
    cable(READ, 'wrong'); pg.wait_for_selector('#dlg', state='hidden', timeout=90000); ok('a wrong byte on the cable is read again', img() == a)
    pg.evaluate("()=>{setCh(10,{name:'REPEATER',rx:14694000,tx:14634000,perm:0,mode:'FM',narrow:false,rxt:'100.0',txt:'D023I',high:false,mid:true,scan:true,busy:true,pid:3});setCh(198,{name:'NOAA',rx:16255000,tx:0,perm:1,mode:'FM',narrow:true,rxt:'',txt:'',high:true,mid:false,scan:false});R.swapCh(0,2);R.delCh(1);touch();draw()}")
    pg.click('nav >> text=FM memory'); pg.click('text=New station'); pg.evaluate("()=>{img.fill(255,0x0cdc+2,0x0cdc+4);touch();draw()}"); ok('a station that was deleted', pg.locator('tbody tr').count() == 3); pg.click('nav >> text=Settings'); pg.screenshot(path='settings.png', full_page=True); lab = pg.locator('.set label').all_inner_texts(); ok('every setting has a line', len(lab) == pg.evaluate("document.querySelectorAll('.set fieldset label').length") > 45, len(lab)); s0 = img()
    for l, v in (('Squelch', '3'), ('Scan resumes', '1'), ('VOX', '2'), ('Light goes off after', '4'), ('Battery saver', '5'), ('VFO B: step', '3'), ('VFO A: power', '2'), ('Side B works with', '2')): pg.get_by_label(l, exact=True).select_option(v)
    for l in ('Key beep', 'Voice prompts', 'Roger beep', 'Keys lock by themselves'): pg.get_by_label(l, exact=True).click()
    for l, v in (('Code 3', '12A#*'), ('Own ID', '456'), ('Start text, line 1', 'HELLO'), ('Tuned to, MHz', '99.5')): e = pg.get_by_label(l, exact=True); e.fill(v); e.press('Tab')
    pg.click('nav >> text=Buttons'); pg.get_by_label('Side key 2 (PF2), held').select_option('6'); pg.screenshot(path='buttons.png'); w = img(); ch = {i - 8: w[i] for i in range(N) if w[i] != s0[i]}
    want = {0xca9: 3, 0xca1: 0x45 & 0x3f | 0x40 ^ 0, 0xca7: 0x40 | 2 | 0x20, 0xcad: 4, 0xcac: 5, 0xca8: 3, 0x1b5e: 0x20, 0xca3: 6, 0x1cc5: 6}
    ok('settings: the bytes they should be', all(w[k + 8] == v for k, v in want.items() if k != 0xca1) and w[0xca9] == (0x45 ^ 4 ^ 1 | 16) and w[0x1e58:0x1e5f] == bytes([1, 2, 10, 15, 14, 255, 255]) and w[0x1e28:0x1e2b] == bytes([4, 5, 6]) and w[0x1c08:0x1c0e] == b'HELLO\0' and w[0x1b38:0x1b3c] == bytes([0x95, 9, 0, 0]), {hex(k): hex(v) for k, v in ch.items()})
    ok('   and nothing else', set(ch) <= {0xca9, 0xca1, 0xca7, 0xcad, 0xcac, 0xca8, 0x1b5e, 0xca3, 0x1cc5, *range(0x1b30, 0x1b34), *range(0x1c00, 0x1c10), *range(0x1e20, 0x1e23), *range(0x1e50, 0x1e57)}, [hex(k) for k in ch])
    ok('a channel’s bytes', w[0x18 + 160:0x28 + 160] == bytes([0, 0x40, 0x69, 0x14, 0, 0x40, 0x63, 0x14, 0, 0x10, 0x23, 0xc0, 0, 0xc4, 0x10, 0]) and w[0x18 + 16 * 198 + 4:0x18 + 16 * 198 + 8] == b'\xff' * 4 and w[0x18 + 16 * 198 + 14] == 0x28, w[0x18 + 160:0x28 + 160].hex(' '))
    if CH:
        r = pg.evaluate("(async()=>Array.from(new Uint8Array(await new Blob(R.build(img)).arrayBuffer())))()"); open('mine.img', 'wb').write(bytes(r))
        code = "import sys;sys.path.insert(0,sys.argv[1])\nimport builtins;builtins._=lambda x:x\nfrom chirp import directory\nfrom chirp.drivers import tdh8\nr=directory.get_radio_by_image('mine.img');print(type(r).__name__)\nfor i in (1,3,11,199):\n m=r.get_memory(i);print(i,m.name,m.freq,m.duplex,m.offset,m.mode,m.power,m.tmode,m.cross_mode,m.rtone,m.ctone,m.dtcs,m.rx_dtcs,m.dtcs_polarity,m.skip)\nprint(r.get_memory(2).empty)\ns={}\ndef go(g):\n for e in g:\n  go(e) if not hasattr(e,'value') else s.__setitem__(e.get_name(),str(e.value))\ngo(r.get_settings());print({k:s.get(k) for k in ('squelch','scanmode','voxgain','ligcon','save','bstep','btnvoice','voiceprompt','rogerprompt','keyautolock','lsidekey4','fmvfo','bworkmode','lowpower')})"
        x = subprocess.run([sys.executable, '-c', code, CH], capture_output=True, text=True); t = x.stdout; print('\n'.join('      ' + l for l in (t or x.stderr[-900:]).splitlines())); ok('CHIRP’s driver reads the same from it', 'TDH8' in t and '11 REPEATER 146940000 - 600000 FM Mid Cross DTCS->Tone' in t and '199 NOAA 162550000 off' in t and 'NFM High' in t and "'squelch': '3', 'scanmode': 'CO', 'voxgain': '2', 'ligcon': '30s', 'save': '1:8', 'bstep': '10.0'" in t and "'lsidekey4': 'Weather'" in t and "'bworkmode': 'CH Mode'" in t and '\nTrue' in t, t)
    first = w
    for k in ('good', 'slow', 'mute', 'lose', 'wrong'):
        asked[0] = 0; was = rd(k + '.start'); cable(WRITE, k); r = fin(); l = open(k + '.log').read(); o = rd(k + '.out')
        ok('written and checked: ' + k, 'without a difference' in r and all(o[i - 8] == w[i] for i in range(0xca8, 0xcb8)) and o[0x10:0x20] == w[0x18:0x28], r); ok('   the power settings, and all behind 1f00, weren’t touched', o[0x1f00:] == was[0x1f00:] and not any(x in l for x in ('write 1f', 'unexpected', 'bad address', 'wrong sum')), l[:400])
        if k == 'good': ok('   everything it doesn’t know stayed as it was', all(o[i - 8] == was[i - 8] for i in range(8, N) if w[i] == a[i] and i not in (0xcdc, 0xcdd, 0x1b78))); cable(WRITE, k); r = fin(); ok('   a second time there is nothing to write', 'Nothing to write' in r, r)
        ok('   asks to switch it off and on only when it is needed', bool(asked[0]) == (k == 'mute'), asked)
    o = rd('good.out'); ok('   its mark is gone on the radio, the others stay', o[0x1b70] & 15 == 13 and o[0xcd4:0xcd8] == b'\xff' * 4 and o[0xcd0:0xcd2] == bytes([0x81, 8]), o[0x1b70])
    cable(WRITE, 'gmrs'); r = fin()
    if 'Before writing' in r: r = fin()
    o = rd('gmrs.out'); ok('a radio in GMRS mode: High and Medium are its High, Low its Low', 'without a difference' in r and o[0x10 + 160 + 14] >> 4 & 3 == 1 and o[0xca0] == 0xca, r)
    cable(WRITE, 'cut'); r = fin(); ok('a write that breaks off says how far it came', 'stopped confirming after 19 of 248' in r or 'without a difference' in r, r); print('     ', r.replace('\n', ' ')[:200])
    cable(WRITE, 'eat'); r = fin(); ok('a change the radio makes is noticed', 'Channel 1: sent' in r, r)
    for k, t in (('g3', 'third-generation TD-H8'), ('h3', 'This is a TD-H3'), ('name', 'calls itself'), ('odd', 'doesn’t look like a TD-H8'), ('dead', 'No answer')): cable(WRITE, k); r = fin(); ok(f'left alone: {k}', t in r and 'write' not in open(k + '.log').read(), r)
    ok('backups before every write', sum('before write' in f for f in os.listdir('store')) >= 7)
    def full(k): pg.evaluate('dirty=false'); pg.click('nav >> text=Firmware'); cable('.bk button', k); return fin()
    r = full('good'); F = [f for f in os.listdir('store') if 'full backup' in f]; ok('full backup, 8 KB, with the power settings', 'Backup complete' in r and 'they look right' in r and len(F) == 1 and rd('store/' + F[0]) == rd('good.out'), r); ok('   it has a date at the top', 'none yet' not in pg.inner_text('#bwhole'))
    [os.remove('store/' + f) for f in F]; pg.reload(); pg.select_option('#radio', 'tdh8')
    for k, t in (('deny', 'didn’t hand over'), ('nocal', 'doesn’t look as expected')): r = full(k); ok(f'without them it says so, and doesn’t count as a full one: {k}', 'Backup not complete' in r and t in r and not [f for f in os.listdir('store') if 'full backup' in f] and 'none yet' in pg.inner_text('#bwhole'), r)
    ok('   what came is saved', any('not complete' in f and rd('store/' + f)[:0x1f00] == a[8:] for f in os.listdir('store')))
    def check(k):
        pg.evaluate('dirty=false'); pg.click('nav >> text=Firmware'); pg.click('text=/^Check radio$/'); pg.locator('#dx select').select_option(R[k][1]); pg.click('dialog >> text=Continue'); t = time.time()
        while pg.inner_text('#dt') not in ('The right radio', 'Another radio', 'No radio answered') and time.time() - t < 90: pg.wait_for_timeout(200)
        r = pg.inner_text('#dlg'); pg.click('#db button:first-child'); return r
    r = check('slow'); ok('check radio', 'The right radio' in r, r); r = check('g3'); ok('check: not a third-generation one', 'The right radio' not in r, r)
    pg.screenshot(path='fw.png', full_page=True); ok('no install button', pg.locator('main button', has_text='Install').count() == 0); openf(IMG); pg.click('nav >> text=Channels'); pg.click('tr[data-i="1"]'); pg.screenshot(path='ch.png'); pg.click('nav >> text=Help'); pg.screenshot(path='help.png', full_page=True)
    ok('no page errors', not errs, errs)
print('all good' if not bad else f'{bad} BAD'); sys.exit(bad)
