# The RT-470X in the program: files, editing, every page, the cable with faults, radios that have to be refused, and CHIRP's own driver, if its folder is given.
#   rt470x.py rt470x.img [chirp [another.img ...]]; made.py makes the first
import atexit, os, shutil, subprocess, sys, time
from playwright.sync_api import sync_playwright
H = os.path.dirname(os.path.abspath(__file__)); C = os.path.dirname(H); IMGS = [os.path.abspath(x) for x in sys.argv[1:2] + sys.argv[3:]]; CH = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else ''; T = '/tmp/t470x'; shutil.rmtree(T, ignore_errors=True); os.makedirs(T); os.chdir(T)
N = 0xb300; rd = lambda f: open(f, 'rb').read(); a = rd(IMGS[0])[:N]; bad = 0
OUT = {*range(0x2000), *range(0x9000, 0x9040), *range(0xa000, 0xa140), *range(0xb000, N)}
def ok(t, c, x=''): global bad; bad += not c; print('ok  ' if c else 'BAD ', t, '' if c else repr(x)[:900], flush=True)
def radio(n, **env):
    open(n, 'wb').write(a); L = subprocess.Popen([sys.executable, H + '/radio_rt470x.py', n, n + '.pty'], env={**os.environ, **env})
    while not os.path.exists(n + '.pty') or not rd(n + '.pty'): time.sleep(.05)
    return L, open(n + '.pty').read()
R = {k: radio(k, **e) for k, e in {'good': {'DEAF': '1'}, 'slow': {'BOOT': '7'}, 'new': {'IDENT': '000000360020dc04'}, 'odd': {'IDENT': '000000240020d004'}, 'ten': {'IDENT': '000000420020f004'}, 'else': {'IDENT': '0136018004000520'}, 'cut': {'CUT': '60'}, 'lose': {'LOSE': '1'}, 'first': {'FIRST': '1'}, 'dead': {'DEAF': '9999'}}.items()}
S = subprocess.Popen(['perl', C + '/server.pl'], env={**os.environ, 'KITSUNE_NO_OPEN': '1', 'KITSUNE_PORTS': ':'.join(p for _, p in R.values()), 'KITSUNE_STORE': T + '/store', 'KITSUNE_UPDATES': T + '/upd', 'KITSUNE_FROM': 'http://127.0.0.1:9/'}, stdout=subprocess.PIPE, text=True); url = S.stdout.readline().strip()
atexit.register(lambda: (S.kill(), [L.kill() for L, _ in R.values()]))
if CH:
    sys.path.insert(0, CH); import builtins; builtins._ = lambda s: s
    from chirp import directory, chirp_common; from chirp.drivers import mml_jc8810
def chirp(f): return mml_jc8810.RT470XRadio(f)
with sync_playwright() as P:
    b = P.chromium.launch(executable_path='/usr/bin/google-chrome'); pg = b.new_page(viewport={'width': 1240, 'height': 860}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.goto(url); pg.select_option('#radio', 'rt470x')
    img = lambda: bytes(pg.evaluate('Array.from(img)')); built = lambda: bytes(pg.evaluate("(async()=>Array.from(new Uint8Array(await new Blob(R.build(img)).arrayBuffer())))()"))
    def fin(): pg.wait_for_selector('dialog >> text=/^(Done|OK|Close)$/', timeout=180000); r = pg.inner_text('#dlg'); pg.click('dialog button.go'); return r
    def cable(what, k): pg.evaluate('dirty=false'); pg.click('header >> text=' + what); pg.locator('#dx select').select_option(R[k][1]); pg.click('dialog >> text=Continue')
    def openf(f):
        pg.evaluate('dirty=false')
        with pg.expect_file_chooser() as c: pg.click('header >> text=Open…')
        c.value.set_files(f); pg.wait_for_timeout(500)
    for f in IMGS:
        openf(f); ok('opens a file', img() == rd(f)[:N]); d = pg.evaluate("()=>{const s=img.slice();for(const i of all(R.nch,hasCh))setCh(i,getCh(i));const d=[];img.forEach((x,i)=>{if(x!==s[i])d.push(i.toString(16)+':'+s[i]+'>'+x)});img.set(s);return d}"); ok('set what get gave changes nothing', not d, d[:12]); ok('saves the same file', built()[:N] == rd(f)[:N])
        d = pg.evaluate("all(R.nch,hasCh).filter(i=>typeof R.fit(getCh(i))==='string').length"); ok('every channel fits', d == 0, d)
        if CH:
            K = chirp(f); g = pg.evaluate("all(R.nch,hasCh).map(i=>[i,getCh(i)])"); q = [m for m in (K.get_memory(i + 1) for i in range(256)) if not m.empty]; ok('CHIRP sees the same channels', [(m.number - 1, m.freq // 10, m.name, m.mode[-2:], m.mode[0] == 'N', str(m.power), m.skip == '') for m in q] == [(i, c['rx'], c['name'], c['mode'], c['narrow'], 'H' if c['high'] else 'M' if c['mid'] else 'L', c['scan']) for i, c in g], (q[:3], g[:3]))
    ok('refuses the files of the others', pg.evaluate("['RT-470','RT-470L','RT-470X_BT','A36plus'].map(m=>{const f=chirpFile(img,{model:m}),n=new TextEncoder().encode(f[2]);return R.parse(new Uint8Array([...f[0],...f[1],...n]))})") == [None] * 4)
    openf(IMGS[0]); t = time.time(); cable('Read radio', 'good'); pg.wait_for_selector('#dlg', state='hidden', timeout=60000); ok('read exactly', img() == a); s = pg.inner_text('body'); ok('says which board', 'the old circuit board' in s); print('     %.1f s' % (time.time() - t))
    pg.evaluate("""()=>{const N={mode:'FM',perm:0,scan:true};setCh(20,{name:'NEW CHANNEL1',rx:14658000,tx:14598000,narrow:true,rxt:'D645I',txt:'100.0',high:false,mid:true,busy:true,pid:2,code:4,...N});setCh(21,{name:'LOW',rx:22350000,tx:22510000,narrow:false,rxt:'D023N',txt:'D754I',high:false,mid:false,...N});
      setCh(255,{...N,name:'TOWER',rx:12150000,tx:12150000,mode:'AM',narrow:false,rxt:'',txt:'',high:true,mid:false,scan:false});const c=getCh(1);c.perm=1;setCh(1,c);R.swapCh(0,2);R.delCh(3);touch();draw()}""")
    n = pg.evaluate("[getCh(20),getCh(21),getCh(255),getCh(1),[...img.slice(640,672)],[...img.slice(32*21+8,32*21+16)]]"); ok('a new channel', n[0] == {'name': 'NEW CHANNEL1', 'rx': 14658000, 'tx': 14598000, 'perm': 0, 'mode': 'FM', 'narrow': True, 'rxt': 'D645I', 'txt': '100.0', 'high': False, 'mid': True, 'scan': True, 'busy': True, 'pid': 2, 'code': 4, 'coded': False} and n[4][12:16] == [4, 2, 2, 0x4c], n)
    ok('Low is 1', n[5][6] == 1 and n[1]['txt'] == 'D754I', n); ok('the air band is AM and doesn’t transmit', n[2]['mode'] == 'AM' and n[2]['perm'] == 1, n[2]); ok('receive only', n[3]['perm'] == 1)
    for t in ('Settings', 'Buttons', 'DTMF'):
        pg.click('nav >> text=' + t); q = pg.evaluate("[...document.querySelectorAll('.page select')].filter(e=>e.selectedOptions[0].textContent.startsWith('as on the radio')).length"); ok(t + ': every value is known', q == 0, q); pg.screenshot(path=t + '.png', full_page=True)
    s0 = img(); pg.click('nav >> text=Settings'); pg.get_by_label('Squelch').select_option('7'); pg.get_by_label('Time limit', exact=True).select_option('4'); pg.get_by_label('Side B shows', exact=True).select_option('1'); pg.get_by_label('Key beep', exact=True).click()
    pg.click('nav >> text=Buttons'); pg.locator('.set fieldset select').nth(0).select_option('8'); pg.locator('.set fieldset select').nth(1).select_option('10'); pg.locator('.set fieldset select').nth(4).select_option('5'); pg.screenshot(path='buttons.png')
    pg.click('nav >> text=DTMF'); pg.get_by_label('Code 3', exact=True).fill('1a*'); pg.get_by_label('Code 3', exact=True).press('Tab'); pg.get_by_label('Name of ID 60', exact=True).fill('BASE'); pg.get_by_label('Name of ID 60', exact=True).press('Tab'); pg.get_by_label('Own ID', exact=True).select_option('4'); pg.get_by_label('Pause between tones').select_option('3')
    w = img(); ch = {hex(i) for i in range(N) if w[i] != s0[i]}; want = {0x9000, 0x9005, 0x9006, 0x901a, 0x902e, 0x902b, 0x9030, 0x902a, 0xa008, *range(0xa040, 0xa045), *range(0xb290, 0xb296)}; ok('only what was set', {int(x, 16) for x in ch} <= want and w[0x902e] == 8 and w[0x902b] == 10 and w[0x9030] == 5 and list(w[0xa040:0xa045]) == [1, 13, 11, 255, 255] and w[0xb290:0xb29a] == b'BASE' + bytes(6), ch)
    open('edited.img', 'wb').write(built())
    if CH:
        K = chirp('edited.img'); m = K.get_memory(21); ok('CHIRP reads the new channel', (m.freq, m.offset, m.duplex, m.name, m.mode, str(m.power), m.rtone, m.rx_dtcs, m.tmode, m.dtcs_polarity[1]) == (146580000, 600000, '-', 'NEW CHANNEL1', 'NFM', 'M', 100.0, 645, 'Cross', 'R'), str(m)); m = K.get_memory(22); ok('and the one with DCS', (str(m.power), m.cross_mode, m.dtcs, m.rx_dtcs, m.dtcs_polarity) == ('L', 'DTCS->DTCS', 754, 23, 'RN') and K.get_memory(256).mode == 'AM' and K.get_memory(256).duplex == 'off', str(m))
        G = {e.get_name(): str(e.value) for g in K.get_settings() for e in g}; ok('CHIRP reads the settings', (G['sql'], G['tot'], G['vfomrb'], G['beep'], G['topkey_sp'], G['skey2_sp'], G['skey3_lp'], G['ani'], G['dtmf.dtmfoff'], G['pttid/2.code'].strip(), G['aninames/29.name'].strip()) == ('7', '240 seconds', 'Channel Mode', 'False', 'Flashlight', 'TX Power Level', 'Monitor', '5', '300 ms', '1A*', 'BASE'), G)
        # and what CHIRP writes, here
        m = chirp_common.Memory(); m.number = 60; m.freq = 446000000; m.name = 'FROM CHIRP'; m.mode = 'NFM'; m.power = K.POWER_LEVELS[1]; m.tmode = 'DTCS'; m.dtcs = m.rx_dtcs = 754; m.dtcs_polarity = 'NR'; K.set_memory(m); K.save_mmap('chirp.img'); openf('chirp.img'); c = pg.evaluate('getCh(59)')
        ok('a channel made by CHIRP', (c['rx'], c['tx'], c['name'], c['narrow'], c['mid'], c['high'], c['rxt'], c['txt']) == (44600000, 44600000, 'FROM CHIRP', True, True, False, 'D754I', 'D754N'), c); openf('edited.img')
    for k in ('good', 'slow', 'new', 'lose'):
        t = time.time(); cable('Write radio', k); r = fin(); print('     %.1f s' % (time.time() - t)); e = rd(k + '.out'); l = open(k + '.log').read()
        ok('written and checked: ' + k, 'without a difference' in r, r); ok('the radio holds what was edited: ' + k, all(e[i] == w[i] for i in OUT), [hex(i) for i in OUT if e[i] != w[i]][:20]); ok('nothing else touched: ' + k, all(e[i] == a[i] for i in range(N) if i not in OUT)); ok('nothing the radio doesn’t expect: ' + k, not any(x in l for x in ('out of order', 'unexpected', 'bad', 'speed')) and 'written 147' in l, l[:400])
        cable('Write radio', k); r = fin(); ok('a second time there is nothing to write', 'Nothing to write' in r, r)
    cable('Write radio', 'odd'); r = fin(); ok('an unknown firmware isn’t written', 'nothing was written' in r and '000000240020d004' in r and not os.path.exists('odd.out'), r)
    cable('Read radio', 'odd'); pg.wait_for_selector('#dlg', state='hidden', timeout=60000); ok('but read, and named', img() == a and '000000240020d004' in pg.inner_text('body')); openf('edited.img')
    cable('Write radio', 'ten'); r = fin(); ok('an RT-470 is left alone', '10 W' in r and not os.path.exists('ten.out'), r); cable('Write radio', 'else'); r = fin(); ok('another radio is left alone', 'in another way' in r and not os.path.exists('else.out'), r)
    cable('Write radio', 'first'); r = fin(); ok('the first block refused', 'first block' in r, r); cable('Write radio', 'cut'); r = fin(); ok('a write that breaks off is said', 'incomplete' in r, r); time.sleep(1); cable('Write radio', 'cut'); r = fin(); ok('and repeated', 'without a difference' in r and rd('cut.out')[:0x2000] == w[:0x2000], r)
    cable('Read radio', 'dead'); r = fin(); ok('no answer', 'No answer' in r, r); ok('backups of what was there', any(rd('store/' + f)[:N] == a for f in os.listdir('store')))
    pg.evaluate("()=>{empty();setCh(0,{...newCh(),name:'ONE'});touch();draw()}")
    for t in ('Settings', 'Buttons', 'DTMF'): pg.click('nav >> text=' + t); ok('no settings in an empty file: ' + t, 'no radio settings' in pg.inner_text('.page'))
    cable('Write radio', 'good'); r = fin(); e = rd('good.out'); ok('the settings stay with a new list', 'without a difference' in r and e[0x2000:] == w[0x2000:] and e[32:0x2000] == b'\xff' * (0x2000 - 32), r)
    pg.click('nav >> text=Firmware'); pg.screenshot(path='fw.png'); ok('no install button', pg.locator('main button', has_text='Install').count() == 0); pg.locator('main button', has_text='Back up').first.click(); pg.locator('#dx select').select_option(R['good'][1]); pg.click('dialog >> text=Continue'); r = fin(); ok('full backup', 'Backup complete' in r, r); f = [x for x in os.listdir('store') if 'full' in x]; ok('it opens', (openf('store/' + f[0]), img() == e)[1])
    def check(sel, k):
        pg.evaluate('dirty=false'); pg.select_option('#radio', sel); pg.click('nav >> text=Firmware'); pg.click('text=/^Check radio$/'); pg.locator('#dx select').select_option(R[k][1]); pg.click('dialog >> text=Continue'); pg.wait_for_function("()=>{const t=document.querySelector('#dt').textContent;return/^(The right radio|Another radio|No radio answered)|didn|failed|problem|wrong/i.test(t)||[...document.querySelectorAll('#db button')].some(b=>/^(OK|Close)$/.test(b.textContent))}", timeout=120000)
        r = pg.inner_text('#dlg'); pg.click('#db button:first-child'); time.sleep(1); return r
    r = check('rt470x', 'good'); ok('check radio', 'The right radio' in r, r); r = check('rt470x', 'odd'); ok('check names an unknown firmware', '000000240020d004' in r and 'The right radio' not in r, r); r = check('uv13pro', 'good'); ok('and from another page', 'cable is an RT-470X' in r, r); r = check('uv13pro', 'odd'); ok('an unknown one doesn’t stop the others', 'No radio answered' in r, r); pg.evaluate('dirty=false'); pg.select_option('#radio', 'rt470x')
    openf('edited.img'); pg.click('nav >> text=Channels'); pg.click('tr[data-i="20"]'); pg.screenshot(path='ch.png'); ok('no page errors', not errs, errs)
print('all good' if not bad else f'{bad} BAD'); sys.exit(bad)
