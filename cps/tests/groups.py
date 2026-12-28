# A list of Add channels as a scan group of the KG-UV9PX+ and KG-UV980P: one block, and every other group keeps its channels. The page with SHTF 200, then
# many made-up memories, and a write to the simulated radio.   groups.py [KG-UV9PX.img]   (made.py makes the memories)
import os, random, re, shutil, subprocess, sys, time
from playwright.sync_api import sync_playwright
H = os.path.dirname(os.path.abspath(__file__)); C = os.path.dirname(H); T = '/tmp/groups'; MINE = [os.path.abspath(x) for x in sys.argv[1:]]; shutil.rmtree(T, ignore_errors=True); os.makedirs(T); os.chdir(T); bad = 0
def ok(t, c, x=''): global bad; bad += not c; print('ok  ' if c else 'BAD ', t, '' if c else repr(x)[:900], flush=True)
def radio(k):
    subprocess.run([sys.executable, H + '/made.py', k, k + '.img'], check=True, capture_output=True); open(k, 'wb').write(open(k + '.img', 'rb').read()[:0x8000]); L = subprocess.Popen([sys.executable, H + f'/radio_{k}.py', k, k + '.pty'])
    while not os.path.exists(k + '.pty') or not open(k + '.pty').read(): time.sleep(.05)
    return L, open(k + '.pty').read()
KINDS = ('uv9px', 'uv980p'); RAD = {k: radio(k) for k in KINDS}
S = subprocess.Popen(['perl', C + '/server.pl'], env={**os.environ, 'KITSUNE_NO_OPEN': '1', 'KITSUNE_PORTS': ':'.join(p for _, p in RAD.values()), 'KITSUNE_STORE': T + '/store', 'KITSUNE_UPDATES': T + '/upd', 'KITSUNE_FROM': 'http://127.0.0.1:9/'}, stdout=subprocess.PIPE, text=True); url = S.stdout.readline().strip()
# What is in a memory: a channel by its content, the slots, and each group with its channels in order
JS = """window.GR=0x940;window.GN=0x970;window.be=a=>img[a]<<8|img[a+1];window.gset=(k,t,a,b)=>{pname(GN+8*k,8,t,0);[a,b].forEach((v,i)=>{img[GR+4*k+2*i]=v>>8;img[GR+4*k+2*i+1]=v&255})};
window.id=i=>JSON.stringify(getCh(i));window.state=()=>{const o=all(R.nch,hasCh);return{ch:o.map(i=>[i+1,id(i)]),groups:[...Array(10).keys()].map(k=>{const a=be(GR+4*k),b=be(GR+4*k+2);return[gname(GN+8*k,8),a,b,o.filter(i=>i+1>=a&&i+1<=b).map(id)]})}};
window.fill=(L,at)=>L.forEach((n,k)=>setCh(at-1+k,{...newCh(),name:n[0],rx:n[1],tx:n[2]??n[1],perm:n[2]===0?1:0,scan:true}));0"""
try:
  with sync_playwright() as P:
    b = P.chromium.launch(executable_path='/usr/bin/google-chrome'); g = b.new_page(viewport={'width': 1240, 'height': 980}); errs = []; g.on('pageerror', lambda e: (errs.append(str(e)), print('PAGE ERROR', (e.stack or str(e))[:700], flush=True))); g.goto(url); g.evaluate(JS); state = lambda: g.evaluate('state()')
    def openf(f):
        g.evaluate('dirty=false')
        with g.expect_file_chooser() as c: g.click('header >> text=Open…')
        c.value.set_files(f); g.wait_for_timeout(500)
    def start(): g.click('nav >> text=Add channels'); g.evaluate('FIND.rows=null;FIND.n=0;draw()'); g.locator('.two .card:has-text("SHTF") >> text=Look and add…').click(); g.click('.bar button.go'); g.wait_for_selector('#db button.go')
    note = lambda: g.inner_text('#dx .note'); sel = lambda n: g.get_by_label(n, exact=True)
    def add(): g.click('#db button.go'); g.wait_for_timeout(300); return g.inner_text('#say')
    def full(k):   # groups that lie in each other, holes, and channels that are in SHTF 200 too
        g.select_option('#radio', k); openf(k + '.img'); g.evaluate("for(const i of all(R.nch,hasCh))R.delCh(i)")
        g.evaluate("""fill([...Array(180).keys()].map(i=>['LOC '+i,14400000+i*1500]),1);fill([...Array(22).keys()].map(i=>['MY G'+(i+1),i<7?46256250+2500*i:i<14?46756250+2500*(i-7):46255000+2500*(i-14)]),312);
          fill([162.55,162.4,162.475,162.425,162.45,162.5,162.525].map((f,i)=>['WX '+(i+1),Math.round(f*1e5),0]),21);fill([...Array(130).keys()].map(i=>['EM '+i,45000000+i*1250,0]),600);fill([...Array(60).keys()].map(i=>['FED '+i,41200000+i*1250+5,0]),810);
          [['PRIORITY',1,299],['ISS',300,310],['GMRS',312,338],['LOCALEM',1,499],['AIR',450,499],['MARS',551,577],['MARINE',500,549],['DISASTER',600,999],['LCL RPT',35,299],['NOAA WX',21,27]].forEach((x,i)=>gset(i,...x))""")
        if k == 'uv9px': g.evaluate("img[0x8a4]=3;img[0x8a5]=0x2a")   # the priority channel is 810
        else: g.evaluate("img[0x8a6]=0x81;img[0x8a7]=0")
        g.evaluate("touch();draw()")
    pri = lambda k: g.evaluate("getCh(be(0x8a4)-1).name" if k == 'uv9px' else "getCh((img[0x8a6]>>4)*100+(img[0x8a6]&15)*10+(img[0x8a7]>>4)-1).name")
    def same(t, A, B, but, gone=()):   # every other group has the channels it had, by receive frequency
        f = lambda G: [re.search(r'"rx":(\d+)', x)[1] for x in G[3]]; w = [(x[0], len(x[3]), len(y[3]), y[1:3]) for n, (x, y) in enumerate(zip(A['groups'], B['groups'])) if n != but and x[0] not in gone and (x[0] != y[0] or f(x) != f(y))]; ok(t, not w, w)
    for k in KINDS:
        print(k); full(k); A = state(); start(); ok('nothing is chosen at first', sel('Scan group').input_value() == '-1' and 'free slots' in note(), note()); ok('all ten are in the choice', sel('Scan group').locator('option').count() == 11)
        sel('Scan group').select_option('3'); ok('a group with a name keeps it, and its channels', sel('Group name').input_value() == 'LOCALEM' and 'It keeps the' in note(), note())
        sel('Group name').fill('SHTF'); t = note(); print('     ', t); dup = int(re.search(r'(\d+) channels are copies', t)[1]); ok('another name: a new group in its place', 'takes the place of LOCALEM' in t and 'copies' in t and 'leave their group' not in t, t); g.screenshot(path=k + '-copy.png')
        sel('Already in the radio').select_option('move'); t = note(); print('     ', t); ok('moved instead: it says what the others lose', 'These leave their group' in t and 'PRIORITY' in t and 'copies' not in t, t); sel('Already in the radio').select_option('copy'); p0 = pri(k); u = g.evaluate('[...img].join()'); said = add(); B = state(); print('     ', said)
        G = B['groups'][3]; names = [re.search(r'"name":"([^"]*)', x)[1] for x in G[3]]; want = [l.split('|')[0].split(' ', 5)[5] for l in open(C + '/channels.txt', encoding='utf-8').read().split('SHTF 200', 1)[1].split('\nset ')[0].split('\n') if l.startswith('ch ')]
        ok(f'SHTF is one block of {len(names)}, in the order of the list', G[0] == 'SHTF' and G[2] - G[1] + 1 == len(names) >= 190 and names == [n[:8].strip() for n in want if n[:8].strip() in names], (G[:3], len(names))); ok('the message says where', f'SHTF is channels {G[1]} to {G[2]}.' in said, said)
        same('the other nine have the channels they had', A, B, 3); ok('nothing is lost', len(B['ch']) == len(A['ch']) + len(names) and {re.search(r'"rx":(\d+)', x[1])[1] for x in A['ch']} <= {re.search(r'"rx":(\d+)', x[1])[1] for x in B['ch']}, (len(A['ch']), len(B['ch']))); ok('the priority channel moved along', pri(k) == p0, (p0, pri(k)))
        v = g.evaluate('[...img].join()'); start(); t = note(); ok('the same list again: its group is chosen already', sel('Scan group').input_value() == '3' and sel('Group name').input_value() == 'SHTF' and 'It keeps the' in t, t); add(); ok('and nothing changes', g.evaluate('[...img].join()') == v)
        g.evaluate('undo()'); ok('one Undo takes it all back', g.evaluate('[...img].join()') in (u, v)); g.evaluate("while(hist.length&&[...img].join()!==%r)undo()" % u); ok('up to the start', g.evaluate('[...img].join()') == u)
        start(); sel('Scan group').select_option('7'); ok('into DISASTER, which has room inside', 'covers channels 600 to 999' in note() and 'new number' not in note(), note()); add(); D = state(); same('   the others are as they were', A, D, 7); ok('   and it has both', len(D['groups'][7][3]) == len(A['groups'][7][3]) + len(names) and D['groups'][7][1:3] == [600, 999], D['groups'][7][:3]); g.evaluate('undo()')
        start(); sel('Scan group').select_option('0'); sel('Group name').fill('SHTF'); sel('Already in the radio').select_option('move'); t = note(); add(); M = state(); ok('moved: no channel twice', len(M['ch']) == len(A['ch']) + len(names) - dup, (len(M['ch']), len(A['ch']))); same('   groups without a channel of the list keep theirs', A, M, 0, ('GMRS', 'NOAA WX', 'LOCALEM', 'LCL RPT')); wx = lambda S: {re.search(r'"rx":(\d+)', x)[1] for x in S['groups'][9][3]}; ok('   a group that moved as a whole still finds its channels', wx(A) <= wx(M), M['groups'][9][:3]); g.evaluate('undo()')
        start(); sel('Scan group').select_option('-1'); add(); N = state(); ok('None: groups as before, channels in free slots', [x[:3] for x in N['groups']] == [x[:3] for x in A['groups']]); g.evaluate('undo()')
        g.evaluate("(()=>{let n=0;for(let i=0;i<R.nch&&all(R.nch,hasCh).length<815;i++)if(!hasCh(i)){setCh(i,{...newCh(),name:'F'+n,rx:15000000+n*500,tx:0,perm:1});n++}touch();draw()})()"); start(); sel('Scan group').select_option('3'); sel('Group name').fill('SHTF'); ok('too full for copies: it says so', 'too few free slots' in note() and sel('Already in the radio').input_value() == 'move', (note(), len(state()['ch']))); A2 = state(); add(); B2 = state(); ok('   and still one block', B2['groups'][3][2] - B2['groups'][3][1] + 1 == len(B2['groups'][3][3]), B2['groups'][3][:3]); ok('   nothing is lost', {re.search(r'"rx":(\d+)', x[1])[1] for x in A2['ch']} <= {re.search(r'"rx":(\d+)', x[1])[1] for x in B2['ch']})
        # to the radio and back
        full(k); start(); sel('Scan group').select_option('3'); sel('Group name').fill('SHTF'); add(); W = state(); g.evaluate('dirty=false'); g.click('header >> text=Write radio'); g.wait_for_selector('dialog >> text=Continue'); g.locator('#dx select').select_option(RAD[k][1]); g.click('dialog >> text=Continue'); g.wait_for_selector('dialog >> text=/^(Done|OK|Close)$/', timeout=120000); r = g.inner_text('#dlg'); g.click('dialog button.go'); ok('written and read back the same', 'without a difference' in r, r)
        g.evaluate('dirty=false'); g.click('header >> text=Read radio'); g.wait_for_selector('dialog >> text=Continue'); g.locator('#dx select').select_option(RAD[k][1]); g.click('dialog >> text=Continue'); g.wait_for_selector('#dlg', state='hidden', timeout=90000); g.evaluate(JS); ok('the radio has the same channels and groups', state() == W)
        g.evaluate('empty()'); start(); ok('an empty file has no groups to choose', g.locator('#dx select').count() == 0); add(); ok('and still takes the list', len(state()['ch']) == len(names))
        # any memory: what must always be true
        r = g.evaluate("""k=>{const wrong=[];let seed=7,did=[0,0,0,0];const rnd=n=>{seed=(seed*1103515245+12345)%2147483648;return Math.floor(seed/2147483648*n)};openBase();
          const G={n:10,ok:()=>true,name:q=>gname(GN+8*q,8),range:q=>[be(GR+4*q)-1,be(GR+4*q+2)-1],put:(q,t,a,b)=>gset(q,t,a+1,b+1)};
          for(let t=0;t<400;t++){for(const i of all(R.nch,hasCh))R.delCh(i);const dens=rnd(100);let u=0,s=0;while(s<R.nch){const run=1+rnd(60),on=rnd(100)<dens;for(let j=0;j<run&&s<R.nch;j++,s++)if(on)setCh(s,{...newCh(),name:'C'+u,rx:14400000+500*u++,tx:0,perm:1})}
           const ng=rnd(11);for(let q=0;q<10;q++){const a=1+rnd(R.nch),b=Math.min(R.nch,a+rnd(300));q<ng?gset(q,'G'+q,a,b):gset(q,'',1,999)}
           const occ=all(R.nch,hasCh),fr=R.nch-occ.length,E=[],n=1+rnd(200);const pool=[...occ];let nw=0;for(let j=0;j<n;j++){if(rnd(3)===0&&pool.length)E.push(pool.splice(rnd(pool.length),1)[0]);else if(nw<fr){nw++;E.push(null)}}if(!E.length)continue;
           const q=rnd(10),add=!!G.name(q)&&rnd(2)===0,copy=rnd(2)===0,P=blockPlan(G,E,q,add,copy);if(!P){did[3]++;if(!copy)wrong.push([t,'no plan for moving']);continue}did[add?1:copy?2:0]++;
           const rx=i=>getCh(i).rx,had=[...Array(10).keys()].map(q=>{const[a,b]=G.range(q);return occ.filter(i=>i>=a&&i<=b).map(rx)}),before=occ.map(rx),named=[...Array(10).keys()].filter(x=>x!==q&&G.name(x)),old=named.map(x=>G.range(x).join());
           let c=0;const put=E.map(s=>{if(s!==null)return s;const i=free(R.nch,hasCh);setCh(i,{...newCh(),name:'N'+c,rx:44000000+500*c++,tx:0,perm:1});return i}),L=put.map(rx);blockDo(G,P,q,G.name(q)||'X',put);
           const now=all(R.nch,hasCh),[a,b]=G.range(q),inside=now.filter(i=>i>=a&&i<=b).map(rx),count=x=>x.reduce((m,v)=>m.set(v,(m.get(v)||0)+1),new Map()),cb=count(now.map(rx)),mem=add?had[q]:[];
           const bad=x=>wrong.push([t,x,add,copy]);if(new Set([...before,...L]).size!==cb.size)bad('a channel is lost');if(!copy&&[...cb.values()].some(v=>v>1))bad('twice');if([...cb.values()].some(v=>v>2))bad('three times');
           if(!L.every(v=>inside.includes(v)))bad('not all in the group');if(inside.length!==new Set([...mem,...L]).size)bad('something else in the group');if(!add&&(b-a+1!==L.length||inside.join()!==L.join()))bad('order');if(a<0||b>=R.nch||a>b)bad('range');
           const out=new Set(copy||add&&0?[]:L.filter(v=>before.includes(v)));for(const x of named){const[c,d]=G.range(x),h=had[x],w=now.filter(i=>i>=c&&i<=d).map(rx),must=h.filter(v=>copy||!out.has(v)||(add&&mem.includes(v)));if(!must.every(v=>w.includes(v)))bad('a group lost a channel: '+x);if(!add&&must.length&&w.length!==must.length&&!h.some(v=>out.has(v)))bad('a group has a stranger: '+x)}
           if(wrong.length>5)break}return{wrong,did}}""".replace('openBase();', ''), k)
        ok(f"400 made-up memories (moved {r['did'][0]}, added to a group {r['did'][1]}, copied {r['did'][2]}, too full {r['did'][3]})", not r['wrong'], r['wrong'])
    for f in MINE:
        g.select_option('#radio', 'uv9px'); openf(f); A = state(); start(); sel('Scan group').select_option('3'); sel('Group name').fill('SHTF'); print('     ', note()); g.screenshot(path='mine.png'); print('     ', add()); B = state(); same('my own file: the other groups have the channels they had', A, B, 3)
        print('     ', [(x[0], x[1], x[2], len(x[3])) for x in A['groups']]); print('     ', [(x[0], x[1], x[2], len(x[3])) for x in B['groups']], len(A['ch']), len(B['ch']))
    ok('no page errors', not errs, errs)
finally: S.kill(); [L.kill() for L, _ in RAD.values()]
print('all good' if not bad else f'{bad} BAD'); sys.exit(bad > 0)
