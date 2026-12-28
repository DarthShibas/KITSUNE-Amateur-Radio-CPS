# Zones against the real firmware: the zone the radio starts in, chosen on the Settings page, a zone each for A and B on the RT-752 and
# the RT-890, two zones for a channel or several, and what an older MIKA gets.
#   zones.py rt4d EMU4D FIRMWARE.bin | rt752 EMU752 FIRMWARE.bin FIXTURE752.py | rt890 EMU890 FIRMWARE.bin      (needs KITSUNE v2.26, MIKA v2.8 and v3.15. Made-up memories; EMU4D built with -DHZ=144000000ull)
import os, shutil, subprocess, sys, time
from playwright.sync_api import sync_playwright
H = os.path.dirname(os.path.abspath(__file__)); C = os.path.dirname(H); K, A = sys.argv[1], [os.path.abspath(x) for x in sys.argv[2:]]; T = '/tmp/zones-' + K; shutil.rmtree(T, ignore_errors=True); os.makedirs(T); os.chdir(T); bad = 0; rd = lambda f: open(f, 'rb').read(); errs = []
def ok(t, c, x=''): global bad; bad += not c; print('ok  ' if c else 'BAD ', t, '' if c else x, flush=True)
if K == 'rt4d':
    subprocess.run([sys.executable, H + '/made.py', 'rt4d', 'new'], check=True); shutil.copy(A[1], 'fw')
    run = lambda mem, script: subprocess.Popen([A[0], 'fw', mem], stdin=subprocess.PIPE, stdout=open('emu.log', 'a'), text=True); boot, end = 'run 14000\n', 'savesf after.bin\nstat\n'
elif K == 'rt890':
    subprocess.run([sys.executable, H + '/made.py', 'rt890', 'new'], check=True); shutil.copy(A[1], 'fw')
    run = lambda mem, script: subprocess.Popen([A[0], 'fw', mem], stdin=subprocess.PIPE, stdout=open('emu.log', 'a'), text=True); boot, end = 'run 9000\n', 'savesf after.bin\nstat\n'
else:
    subprocess.run([sys.executable, A[2], 'fw', 'new', A[1]], check=True)
    run = lambda mem, script: subprocess.Popen([A[0], 'fw', mem], stdin=subprocess.PIPE, stdout=open('emu.log', 'a'), text=True); boot, end = 'adc 8 3050\nbk 1\npins 2\nrun 3500\nidle 40\n', 'save x after.bin\nstat\n'
def radio(mem, script): p = run(mem, script); p.stdin.write(boot + script + end); p.stdin.close(); return p
radio('new', 'run 60000\n' if K == 'rt4d' else 'run 5000\n').wait(); shutil.copy('after.bin', 'mem'); shutil.copy('mem', 'fresh')	# its first start
def session(work, shot):
    if os.path.exists('pty.name'): os.remove('pty.name')
    p = radio('mem', ('idle 6\npty\n' if K == 'rt890' else 'pty 60\n') + 'run %d\nshot %s.ppm\n' % ({'rt4d': 45000, 'rt890': 11000}.get(K, 6000), shot))
    while not os.path.exists('pty.name') or not rd('pty.name'): time.sleep(.1)
    time.sleep(.5); s = subprocess.Popen(['perl', C + '/server.pl'], env={**os.environ, 'KITSUNE_NO_OPEN': '1', 'KITSUNE_PORTS': open('pty.name').read(), 'KITSUNE_STORE': T + '/store', 'KITSUNE_UPDATES': T + '/u'}, stdout=subprocess.PIPE, text=True); url = s.stdout.readline().strip()
    try:
        with sync_playwright() as P:
            b = P.chromium.launch(executable_path='/usr/bin/google-chrome'); g = b.new_page(viewport={'width': 1240, 'height': 900}); g.on('pageerror', lambda e: errs.append(str(e))); g.goto(url); g.select_option('#radio', K)
            g.click('header >> text=Read radio'); g.click('dialog >> text=Continue'); t = time.time()
            while g.evaluate("document.querySelector('#dlg').open||!document.querySelector('tbody tr')"): g.wait_for_timeout(300); assert time.time() - t < 400, g.inner_text('#dlg')
            work(g); g.evaluate('dirty=false;keep()'); b.close()
        p.wait(400)
    finally: s.kill(); p.kill()
    shutil.copy('after.bin', 'mem')
def write(g): g.click('header >> text=Write radio'); g.click('dialog >> text=Continue'); g.wait_for_selector('dialog >> text=/^(Done|OK|Close)$/', timeout=400000); r = g.inner_text('#dlg'); g.click('dialog button.go'); ok('written, read back the same', 'without a difference' in r, r.replace('\n', ' | '))
def zone(g, side='A'): g.click('nav >> text=Settings'); return g.get_by_label('Zone', exact=True) if K == 'rt4d' else g.locator(f'.set label:has-text("Zone on side {side}") + select') if K in ('rt890', 'rt752') else 0
said = lambda g, *side: zone(g, *side).evaluate('e=>e.selectedOptions[0].textContent')
# The list SHTF 200 as the page Add channels makes it, for this radio
LIST = [l.split('|')[0].split(' ', 5)[1:] for l in open(C + '/channels.txt', encoding='utf-8').read().split('SHTF 200', 1)[1].split('\nset ')[0].split('\n') if l.startswith('ch ')]
PUT = "L=>{const P=[];let no=0;for(const[rx,tx,m,t,name]of L){const c=takes({...newCh(),name:name.slice(0,R.nameLen),rx:hz(rx),tx:m==='AM'||!+tx?0:hz(tx),mode:m==='NFM'?'FM':m,narrow:m==='NFM',txt:t==='-'?'':t,perm:m==='AM'||!+tx?1:0});if(typeof c==='string'){no++;continue}const s=free(R.nch,hasCh);setCh(s,c);P.push(s)}window.shtf=P;return[P.length,no]}"
MANY = "(n,at,z)=>{const P=[];for(let i=0;i<n;i++){const s=free(R.nch,hasCh);setCh(s,{...newCh(),name:z+' '+(i+1),rx:at+i*500,tx:at+i*500,mode:'FM',scan:true});P.push(s)}return P}"
if K == 'rt4d':
    def first(g):
        g.evaluate("(()=>{const many=%s;R.picker('Second').done(many(3,14500000,'S'));})()" % MANY); ok('the radio takes all 200 of SHTF 200', g.evaluate(PUT, LIST) == [200, 0]); g.evaluate("R.picker('SHTF').done(shtf);touch();draw()")
        ok('the zones are in the choice', zone(g).locator('option').all_inner_texts() == ['All Channels', 'Local', 'Second', 'SHTF'], zone(g).locator('option').all_inner_texts()); zone(g).select_option(label='SHTF'); g.screenshot(path='set.png'); write(g)
    def second(g):
        ok('the radio is in SHTF', said(g) == 'SHTF', said(g)); g.click('nav >> text=Zones'); g.locator('tbody tr', has_text='Local').click(); g.click('text=Delete zone'); ok('a zone before it is deleted: still SHTF', said(g) == 'SHTF', said(g)); write(g)
    def third(g):
        ok('and on the radio', said(g) == 'SHTF', said(g)); ok('200 channels', g.evaluate("R.sets().find(z=>z.name==='SHTF').m.length") == 200)
        g.click('nav >> text=Zones'); g.locator('tbody tr', has_text='SHTF').click(); g.click('text=Delete zone'); ok('the zone itself is deleted: All Channels', said(g) == 'All Channels', said(g)); g.evaluate('undo()'); ok('Undo brings both back', said(g) == 'SHTF', said(g))
        ok('its last channel is deleted: All Channels', g.evaluate("(()=>{const z=R.sets().find(z=>z.name==='Second').m,s=R.sets().find(z=>z.name==='SHTF').m;for(const i of s)R.delCh(i);touch();return R.sets().length})()") >= 1 and said(g) == 'All Channels', said(g))
elif K == 'rt890':
    want = {}; LS, EX = 0x9000, 0x100
    def first(g):
        ok('a new radio: no channel is in a zone', g.evaluate("R.sets().length") == 0); ok('the radio takes the list SHTF 200, without what it can\'t do', sum(g.evaluate(PUT, LIST)) == 200)
        g.evaluate("(()=>{const many=%s,L=many(3,14500000,'L');rename890(0,'SHTF');for(const i of shtf)setCh(i,{...getCh(i),lists:1});for(const i of L)setCh(i,{...getCh(i),lists:2});setCh(L[1],{...getCh(L[1]),lists:0x83});img[0x1000+32*L[2]+19]=255;touch();draw()})()" .replace("rename890(0,'SHTF')", "(wr16(%d,0xA12B),pname(%d,10,'SHTF',32))" % (LS, LS + 16)) % MANY)
        ok('all eight, as older firmware left it: in none', 'L 3' not in str(g.evaluate("R.sets().map(z=>z.m.map(i=>getCh(i).name))")))
        g.click('nav >> text=Zones'); g.locator('tbody tr').nth(1).click(); f = g.locator('aside fieldset input').first; f.fill('Local'); f.press('Tab'); a = g.get_by_label('Add channel'); a.fill('1'); a.press('Tab'); g.get_by_label('Add channel').fill('3-4, 6'); g.get_by_label('Add channel').press('Tab'); ok('a list of slots goes into a zone', g.locator('.mem > div').count() == 6, g.locator('.mem').inner_text()); g.locator('.mem button').nth(1).click(); g.locator('.mem button').nth(1).click(); g.locator('.mem button').nth(1).click(); g.wait_for_timeout(100); g.screenshot(path='page.png')
        zone(g).select_option(label='SHTF'); zone(g, 'B').select_option(label='Local'); want['n'] = g.evaluate('R.sets().map(z=>[z.name,z.m])'); print('  ', [(n, len(m)) for n, m in want['n']]); ok('three zones', [n for n, m in want['n']] == ['SHTF', 'Local', 'Zone 8'] and len(want['n'][1][1]) == 3, want['n'][1:]); write(g)
    def second(g):
        ok('A is in SHTF, B in Local', (said(g), said(g, 'B')) == ('SHTF', 'Local'), (said(g), said(g, 'B'))); ok('every zone of every channel is there', g.evaluate('R.sets().map(z=>[z.name,z.m])') == want['n']); ch = g.evaluate('[rd16(0x3c),rd16(0x3e),img[0x3b]&6]'); m = dict((n, m) for n, m in want['n'])
        ok('and each side is on a channel of its zone, where it shows channels', ch[2] and all(c in m[z] for c, b, z in zip(ch, (2, 4), ('SHTF', 'Local')) if ch[2] & b), ch); g.click('nav >> text=Buttons'); ok('held * opens the zones', 'Zones' in g.evaluate("[...document.querySelectorAll('.set fieldset select')].map(e=>e.selectedOptions[0].textContent)")); g.screenshot(path='buttons.png')
    # What Write radio would send when the file or else the radio is of an older version (mark 2: v3.14, 0: before): the mark, held *, pressed *, the zones of A and B, and the one zone up to v3.14
    P = "([file,mark,held])=>{const old=img.slice(),keep=img.slice(),K=[%d,%d],r=[],put=(n,m,h,s,a,b,z)=>{n[0x44]=n[0x44]&63|m<<6;n[K[0]]=h;n[K[1]]=s;n[0x49]=a;n[0x4a]=b;n[0x10f]=n[0x10f]&254|(z?0:1);if(z)n[0x100]=n[0x100]&31|z-1<<5};if(file){put(img,mark,held,11,0,0,2);put(old,3,35,11,1,1,0)}else{put(old,mark,24,11,0,0,1);put(img,3,held,35,2,1,0)}img[0x1000]^=1;const p=R.plan(old)[0];for(const m of [0,2,3])for(const h of [0,24,35])for(const s of [0,11,35])for(const a of [0,1,2])for(const b of [0,1,2])for(const z of [0,1,2]){const n=img.slice();put(n,m,h,s,a,b,z);if(p.good(n))r.push([m,h,s,a,b,z])}img.set(keep);return r}" % (EX + 11, EX + 24)
    def third(g):
        for t, a, w in (('a file from before v3.14: held * gets the zones, A and B the zone of the file', [1, 0, 24], [3, 35, 11, 2, 2, 2]), ('a file of v3.14: the same', [1, 2, 35], [3, 35, 11, 2, 2, 2]), ('   and another held * stays', [1, 2, 24], [3, 24, 11, 2, 2, 2]),
                        ('a radio before v3.14: held * shows the frequency again, and * nothing it doesn\'t know. The zone is that of A', [0, 0, 35], [0, 24, 0, 0, 0, 2]), ('a radio with v3.14: held * stays, the zone is that of A', [0, 2, 35], [2, 35, 35, 0, 0, 2])): r = g.evaluate(P, a); ok(t, r == [w], r)
else:
    def first(g):
        ok('the radio takes all 200 of SHTF 200', g.evaluate(PUT, LIST) == [200, 0]); ok('two zones are possible', g.evaluate("(()=>{const many=%s,L=many(3,14500000,'L'),X=shtf;pname(32992+8,12,'LOCAL',0);pname(32992+20,12,'SHTF',0);for(const i of L)setCh(i,{...getCh(i),zone:1});for(const i of X)setCh(i,{...getCh(i),zone:2});setCh(L[1],{...getCh(L[1]),zone2:2});touch();draw();return [getCh(L[1]).zone,getCh(L[1]).zone2]})()" % MANY) == [1, 2])
        zone(g).select_option(label='SHTF'); zone(g, 'B').select_option(label='LOCAL'); g.click('nav >> text=Zones'); f = g.locator('.set input'); f.nth(5).fill('5'); f.nth(5).press('Tab'); f.nth(7).fill('6'); f.nth(7).press('Tab')
        g.wait_for_timeout(200); g.screenshot(path='page.png'); print('  ', g.evaluate('[1,2,3,4].map(z=>all(R.nch,hasCh).filter(i=>getCh(i).zone===z||getCh(i).zone2===z).length)')); want['n'] = g.evaluate('R.sets().map(z=>[z.name,z.m])'); write(g)
    want = {}
    def second(g):
        ok('A is in SHTF, B in LOCAL', (said(g), said(g, 'B')) == ('SHTF', 'LOCAL'), (said(g), said(g, 'B'))); c = g.evaluate('[rd16(33120+32),rd16(33120+34),img[33120+36],img[33120+37]]'); m = dict((n, m) for n, m in want['n']); ok('and each side is on a channel of its zone', c[0] in m['SHTF'] and c[1] in m['LOCAL'] and c[2:] == [1, 1], c)
        ok('both zones of every channel are there', g.evaluate('R.sets().map(z=>[z.name,z.m])') == want['n'], g.evaluate('R.sets().map(z=>[z.name,z.m])'))
    def third(g):
        w = g.evaluate("(()=>{const old=img.slice();old[33120+41]=8;const i=all(R.nch,hasCh).find(i=>getCh(i).zone2),a=i<500?32*i:0,L=[],q=R.plan(old).map(t=>t.name);return [img[a+17]>15,q]})()"); ok('a radio with v2.6 would get one zone for each channel', w[0] and any('Channels' in x for x in w[1]), w)
        # What Write radio would send when the file or else the radio is of v2.7, with one zone for both sides: is it the zone of A, of B, and which side goes to channels?
        P = "([mine,old])=>{const keep=img.slice(),M=33120,sum=n=>{let c=0x5aa5;for(let i=0;i<148;i++)c=((c<<1|c>>15)&0xffff)+n[M+i]&0xffff;n[M+148]=c&255;n[M+149]=c>>8},put=(n,[r,a,b])=>{n[M+41]=r;n[M+28]=a;n[M+42]=b;n[M+36]=n[M+37]=0;sum(n)};const o=img.slice();put(o,old);put(img,mine);const p=R.plan(o).find(t=>/Settings/.test(t.name)),r=[];for(let a=0;a<4;a++)for(let b=0;b<4;b++){const n=o.slice();n[M+28]=a;n[M+42]=b;if(p&&p.good(n))r.push([a,b])}img.set(keep);return p?r:'nothing'}"
        for t, a, r0 in (('a file of v2.7, a radio of v2.8: both sides get its zone', [[9, 2, 0], [10, 1, 3]], [[2, 2]]), ('both v2.8', [[10, 2, 3], [10, 1, 1]], [[2, 3]]), ('   nothing to do', [[10, 2, 3], [10, 2, 3]], 'nothing'), ('   only B', [[10, 2, 3], [10, 2, 1]], [[2, 3]]),
                         ('a radio of v2.7: the zone of A, and the byte for B is not looked at', [[10, 2, 3], [9, 1, 0]], [[2, 0], [2, 1], [2, 2], [2, 3]])): r = g.evaluate(P, a); ok(t, r == r0, r)
session(first, 'one'); session(second, 'two'); session(third, 'three')
if K != 'rt4d':	# a list goes into a zone and names it, all in one window
    def add(g, card):
        g.click('nav >> text="Add channels"'); g.wait_for_timeout(900); g.locator('.two .card', has_text=card).first.locator('text=Look and add…').click(); g.click('.bar button.go'); g.wait_for_selector('#dx select'); return g.locator('#dx select'), g.locator('#dx input')
    sets = lambda g: {z: n for z, n in g.evaluate("R.sets().map(z=>[z.name,z.m.length])")}
    def fourth(g):
        N = g.evaluate(PUT.replace('setCh(s,c);P.push(s)', 'P.push(1)').replace('const s=free(R.nch,hasCh);', ''), LIST)[0]; want['N'] = N; z, n = add(g, 'SHTF 200'); ok('no zone unless one is chosen, and then no name either', z.input_value() == '0' and n.is_disabled() and n.input_value() == '')
        z.select_option('3'); ok('a zone without a name gets the name of the list', n.is_enabled() and n.input_value() == 'SHTF 200', n.input_value()); g.screenshot(path='add.png')
        n.fill('SHTF'); g.click('#db button.go'); g.wait_for_timeout(200); ok('or another one, typed there', sets(g).get('SHTF') == N, sets(g))
        z, n = add(g, 'Railroad'); z.select_option('3'); ok('a zone that has a name keeps it', n.input_value() == 'SHTF', n.input_value()); z.select_option('4'); had = n.input_value(); n.fill(''); g.click('#db button.go'); g.wait_for_timeout(200); ok('no name: it stays Zone 4', had != '' and 'SHTF' in sets(g) and g.evaluate("gname(32992+8+36,12)" if K == 'rt752' else "gname(0x9000+16+30,10).trim()") == '', (had, sets(g)))
        zone(g).select_option(label='SHTF'); write(g)
    def fifth(g): ok('the radio has the zone, its name and its channels', said(g) == 'SHTF' and sets(g).get('SHTF') == want['N'], (said(g), sets(g)))
    shutil.copy('fresh', 'mem'); session(fourth, 'four'); session(fifth, 'five')
ok('no page errors', not errs, errs); log = open('emu.log').read(); ok('the firmware never crashed', 'FAULT' not in log and 'WATCHDOG' not in log); print('failed:', bad); sys.exit(bad > 0)
