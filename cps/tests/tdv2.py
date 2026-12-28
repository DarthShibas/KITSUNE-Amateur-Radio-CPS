# The TD-V2 in the program: files, editing, settings, the button, cable, faults, and a TD-M8S, which has to be left alone. tdv2.py tdv2.img tdm8s.img; made.py makes both
import atexit, os, shutil, signal, subprocess, sys, time
from playwright.sync_api import sync_playwright
H = os.path.dirname(os.path.abspath(__file__)); C = os.path.dirname(H); IMGS = [os.path.abspath(x) for x in sys.argv[1:3]]; T = '/tmp/tdv2'; shutil.rmtree(T, ignore_errors=True); os.makedirs(T); os.chdir(T)
N = 0x3e0; rd = lambda f: open(f, 'rb').read(); a, m8 = (rd(f)[:N] for f in IMGS); bad = 0
OUT = {*range(0x10, 0x110), *range(0x2b0, 0x2c0), *range(0x3c0, 0x3c8)}  # what may ever be written
def ok(t, c, x=''): global bad; bad += not c; print('ok  ' if c else 'BAD ', t, '' if c else repr(x)[:900], flush=True)
def radio(n, mem, **env):
    open(n, 'wb').write(mem); L = subprocess.Popen([sys.executable, H + '/radio_tdm8s.py', n, n + '.pty'], env={**os.environ, 'V2': '1', **env})
    while not os.path.exists(n + '.pty') or not rd(n + '.pty'): time.sleep(.05)
    return L, open(n + '.pty').read()
zero = bytearray(a); zero[0x2c0:0x2c8] = bytes(8)     # zeros where a TD-M8S has settings: the name at 0x3d0 decides
noname = bytearray(a); noname[0x3d0:0x3d8] = b'\xff' * 8  # without that name
odd = bytearray(a); odd[0x3c1] = 77                   # settings that can't be
calm = bytearray(m8); calm[0x3c0:0x3c4] = bytes([1, 2, 3, 4])  # a TD-M8S whose calibration looks like a TD-V2's settings
R = {k: radio(k, bytes(m), **e) for k, (m, e) in {'good': (a, {'DEAF': '1'}), 'slow': (a, {'SLOW': '1'}), 'zero': (zero, {}), 'noname': (noname, {}), 'odd': (odd, {}), 'm8': (m8, {'V2': '0'}), 'calm': (calm, {'V2': '0'}), 'cut': (a, {'CUT': '20'}), 'lose': (a, {'LOSE': '1'}), 'eat': (a, {'EAT': '1'}), 'drop': (a, {'DROP': '30'}), 'none': (a, {'NOACK': '1'}), 'part': (a, {'NOACK': '12'}), 'stop2': (a, {'STOP2': '1'}), 'real': (a, {'TIRED': '1'}), 'garble': (a, {'GARBLE': '1'}), 'dead': (a, {'DEAF': '999'})}.items()}
S = subprocess.Popen(['perl', C + '/server.pl'], env={**os.environ, 'KITSUNE_NO_OPEN': '1', 'KITSUNE_PORTS': ':'.join(p for _, p in R.values()), 'KITSUNE_STORE': T + '/store', 'KITSUNE_UPDATES': T + '/upd', 'KITSUNE_FROM': 'http://127.0.0.1:9/'}, stdout=subprocess.PIPE, text=True); url = S.stdout.readline().strip()
atexit.register(lambda: (S.kill(), [L.kill() for L, _ in R.values()]))
with sync_playwright() as P:
    b = P.chromium.launch(executable_path='/usr/bin/google-chrome'); pg = b.new_page(viewport={'width': 1240, 'height': 860}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.goto(url); pg.select_option('#radio', 'tdv2')
    img = lambda: bytes(pg.evaluate('Array.from(img)')); own = lambda m: m[:0x2d0] + m[0x2d1:]; now = ['']
    def fin():  # the person at the radio: switches it off and on when the program asks for it
        while True:
            pg.wait_for_selector('dialog >> text=/^(Done|OK|Close|Continue)$/', timeout=180000); r = pg.inner_text('#dlg')
            if 'Switch the radio off and on' not in r.split('\n')[0]: pg.click('dialog button.go'); return r
            R[now[0]][0].send_signal(signal.SIGUSR1); time.sleep(.2); pg.click('dialog >> text=/^Continue$/')
    def cable(what, k): now[0] = k; pg.evaluate('dirty=false'); pg.click('header >> text=' + what); pg.locator('#dx select').select_option(R[k][1]); pg.click('dialog >> text=Continue')
    def openf(f):
        pg.evaluate('dirty=false')
        with pg.expect_file_chooser() as c: pg.click('header >> text=Open…')
        c.value.set_files(f); pg.wait_for_timeout(300)
    openf(IMGS[0]); ok('opens a file', img() == a); ok('channels at 0x10', pg.evaluate("[0,6,7,14,15].map(i=>getCh(i).name)") == ['FRS 1', 'FRS 7', 'FRS 15', 'FRS 22', 'FRS 1'])
    d = pg.evaluate("()=>{const s=img.slice();for(const i of all(R.nch,hasCh))setCh(i,getCh(i));const d=[];img.forEach((x,i)=>{if(x!==s[i])d.push(i.toString(16)+':'+s[i]+'>'+x)});img.set(s);return d}"); ok('set what get gave changes nothing', not d, d)
    q = pg.evaluate("(l)=>l.map(m=>RADIOS.filter(r=>r.parse(new Uint8Array(m))).map(r=>r.id).join())", [list(x) for x in (a, zero, noname, odd, m8, calm)]); ok('which radio takes which file', q == ['tdv2', 'tdv2', 'tdv2', '', 'tdm8s', 'tdm8s'], q)
    # the bytes its maker's program writes: FreqToData, SubAudioToData and writeInfo in its CPS.exe
    n = pg.evaluate("()=>{const s=img.slice(),r=[];setCh(5,{name:'',rx:46268750,tx:46268750,perm:0,mode:'FM',narrow:true,rxt:'141.3',txt:'D023I',high:false,mid:false,scan:true,busy:false});r.push([...img.slice(0x60,0x70)]);setCh(5,{...getCh(5),high:true,scan:false,busy:true,narrow:false,rxt:'67.0',txt:'D743N'});r.push([...img.slice(0x60,0x70)]);img.set(s);return r}")
    ok('a channel as its maker’s program writes it', n[0][:13] == [0x50, 0x87, 0x26, 0x46] * 2 + [0x13, 0x14, 0x23, 0xc0, 4 | 1] and n[1][8:13] == [0x70, 0x06, 0x43, 0x87, 16 | 8], [[hex(x) for x in y] for y in n])
    cable('Read radio', 'good'); pg.wait_for_selector('#dlg', state='hidden', timeout=60000); ok('read exactly', img() == a)
    cable('Read radio', 'slow'); pg.wait_for_selector('#dlg', state='hidden', timeout=60000); ok('read with a pause in the answer', img() == a)
    pg.evaluate("()=>{setCh(4,{name:'x',rx:46272500,tx:46772500,perm:0,mode:'FM',narrow:false,rxt:'',txt:'100.0',high:false,mid:false,scan:false,busy:true});const c=getCh(1);c.perm=1;setCh(1,c);R.swapCh(0,2);R.delCh(15);touch();draw()}")
    pg.click('nav >> text=Settings'); lab = pg.locator('.set label').all_inner_texts(); ok('all 14 lines of settings', len(lab) == 14, lab); s0 = img()
    pg.get_by_label('Squelch').select_option('5'); pg.get_by_label('Time limit', exact=True).select_option('6'); pg.get_by_label('VOX level').select_option('4'); pg.get_by_label('Key beep').click(); pg.get_by_label('Scan', exact=True).click(); pg.screenshot(path='settings.png', full_page=True)
    pg.click('nav >> text=Buttons'); pg.get_by_label('Side key, pressed').select_option('2'); pg.screenshot(path='buttons.png'); w = img(); ch = {i: w[i] for i in range(N) if w[i] != s0[i]}; ok('only what was set', ch == {0x3c1: 5, 0x3c3: 6, 0x2b4: 4, 0x3c0: s0[0x3c0] ^ 1, 0x2b2: s0[0x2b2] ^ 1, 0x3c2: 2}, ch)
    for k in ('good', 'slow', 'lose', 'zero', 'noname', 'cut', 'drop', 'stop2', 'real'):
        cable('Write radio', k); r = fin(); l = open(k + '.log').read(); o = rd(k + '.out'); was = rd(k)
        ok('written and checked: ' + k, 'without a difference' in r and all(o[i] == w[i] for i in OUT), r); ok('   nothing else was touched', all(o[i] == was[i] for i in range(N) if i not in OUT and i != 0x2d0)); ok('   nothing the radio doesn’t expect', not any(x in l for x in ('unexpected', 'bad', 'write while', 'read while')), l[:400])
        if k in ('good', 'zero'): cable('Write radio', k); r = fin(); ok('   a second time there is nothing to write', 'Nothing to write' in r, r)
    cable('Write radio', 'eat'); r = fin(); ok('a change in the calibration is noticed', 'Calibration, 301: sent' in r and 'came back 7f' in r, r)
    for k in ('m8', 'calm'): cable('Write radio', k); r = fin(); ok(f'a TD-M8S is left alone, and named: {k}', 'looks like a TD-M8S' in r and not os.path.exists(k + '.out'), r)
    cable('Write radio', 'odd'); r = fin(); ok('an unknown layout is left alone, and shown', 'laid out in another way' in r and '3c0: 03 4d 01 04' in r and not os.path.exists('odd.out'), r)
    cable('Write radio', 'garble'); r = fin(); ok('a garbled radio isn’t written', 'garbled' in r and not os.path.exists('garble.out'), r)
    cable('Write radio', 'none'); r = fin(); ok('no block taken: says so', 'took none' in r and not os.path.exists('none.out'), r); cable('Write radio', 'part'); r = fin(); ok('a part taken: says how much', 'took 11 of 35' in r, r)
    cable('Read radio', 'dead'); r = fin(); ok('no answer', 'No answer' in r, r); ok('backups of what was there', any(rd('store/' + f)[:N] == a for f in os.listdir('store')), os.listdir('store'))
    pg.evaluate("()=>{empty();newAt(0)}"); f = pg.evaluate("(async()=>Array.from(new Uint8Array(await new Blob(R.build(img)).arrayBuffer())))()"); q = pg.evaluate("f=>RADIOS.filter(r=>r.parse(new Uint8Array(f))).map(r=>r.id).join()", f); ok('a new list opens as a TD-V2’s only', q == 'tdv2', q)
    for t in ('Settings', 'Buttons'): pg.click('nav >> text=' + t); ok('no settings in an empty file: ' + t, 'no radio settings' in pg.inner_text('.page'))
    R['good'][0].send_signal(signal.SIGUSR1); time.sleep(1); cable('Write radio', 'good'); r = fin(); e = rd('good.out'); ok('the settings stay with a new list', 'without a difference' in r and own(e)[0x110:] == own(w)[0x110:] and e[0x20:0x110] == b'\xff' * 0xf0, r)
    def check(sel, k):
        pg.evaluate('dirty=false'); pg.select_option('#radio', sel); pg.click('nav >> text=Firmware'); pg.click('text=/^Check radio$/'); pg.locator('#dx select').select_option(R[k][1]); pg.click('dialog >> text=Continue'); t = time.time()
        while pg.inner_text('#dt') not in ('The right radio', 'Another radio', 'No radio answered') and time.time() - t < 90: pg.wait_for_timeout(200)
        r = pg.inner_text('#dlg'); pg.click('#db button:first-child'); return r
    r = check('tdv2', 'slow'); ok('check radio', 'The right radio' in r, r); r = check('tdv2', 'm8'); ok('check: a TD-M8S', 'cable is a TD-M8S' in r, r); r = check('tdm8s', 'slow'); ok('and from the page of the TD-M8S', 'cable is a TD-V2' in r, r)
    pg.evaluate('dirty=false'); pg.select_option('#radio', 'tdv2'); pg.screenshot(path='fw.png'); ok('no install button', pg.locator('main button', has_text='Install').count() == 0); openf(IMGS[0]); pg.click('nav >> text=Channels'); pg.click('tr[data-i="8"]'); pg.screenshot(path='ch.png'); pg.click('nav >> text=Help'); pg.screenshot(path='help.png', full_page=True)
    ok('no page errors', not errs, errs)
print('all good' if not bad else f'{bad} BAD'); sys.exit(bad)
