# The small app for the SD card (sdcard/sdcard.c) with the program, on Linux: the program runs as a user who may not open the card, and only the app may, through its group.
# card.py, as root. Needs gcc. On a real Mac: mac_card.sh
import os, shutil, subprocess, sys, tempfile, urllib.parse, urllib.request, urllib.error, time
H = os.path.dirname(os.path.abspath(__file__)); C = os.path.dirname(H); T = tempfile.mkdtemp(prefix='card-', dir='/tmp'); bad = 0; UID = 65534; GID = 54321
os.chmod(T, 0o755); N = 130496; a = bytes(i * 7 % 251 for i in range(N)); b = bytes(i * 11 % 251 for i in range(N)); HOME = T + '/home'; W = HOME + '/Library/Application Support/KITSUNE CPS'
def ok(t, c, x=''): global bad; bad += not c; print('ok  ' if c else 'BAD ', t, '' if c else str(x)[:300], flush=True)
rd = lambda f: open(f, 'rb').read()
def card(n, d, top='cards'):
    p = f'{T}/{top}/{n}'; os.makedirs(p + '/FT5D/BACKUP'); f = p + '/FT5D/BACKUP/BACKUP.dat'; open(f, 'wb').write(d); os.chmod(f, 0o660); os.chown(f, 0, GID)
    for x in (p + '/FT5D/BACKUP', p + '/FT5D', p): os.chmod(x, 0o770); os.chown(x, 0, GID)
    return f
os.makedirs(W); [os.chown(x, UID, UID) for x in (HOME, HOME + '/Library', HOME + '/Library/Application Support', W)]
subprocess.run(['gcc', '-O2', '-Wall', '-Wextra', '-Werror', '-o', T + '/app', C + '/sdcard/sdcard.c'], check=True); shutil.copy(T + '/app', T + '/stranger'); os.chown(T + '/app', 0, GID); os.chmod(T + '/app', 0o2755)
open(T + '/silent', 'w').write('#!/bin/sh\nexit 0\n'); os.chmod(T + '/silent', 0o755)
good = card('MY CARD', a); card('EMPTY', a); os.remove(T + '/cards/EMPTY/FT5D/BACKUP/BACKUP.dat'); card('LONG', bytes(5_000_001))
class Server:
    def __init__(self, app, top='cards', wait='5'):
        def low(): os.setgroups([]); os.setgid(UID); os.setuid(UID)
        self.p = subprocess.Popen(['perl', C + '/server.pl'], preexec_fn=low, cwd='/', env={'PATH': os.environ['PATH'], 'HOME': HOME, 'KITSUNE_NO_OPEN': '1', 'KITSUNE_PORTS': '/dev/null', 'KITSUNE_CARDS': T + '/' + top, 'KITSUNE_CARDWORK': W, 'KITSUNE_CARDAPP': T + '/' + app, 'KITSUNE_CARDWAIT': wait, 'KITSUNE_STORE': HOME + '/store', 'KITSUNE_UPDATES': HOME + '/upd', 'KITSUNE_FROM': 'http://127.0.0.1:9/'}, stdout=subprocess.PIPE, text=True)
        self.url = self.p.stdout.readline().strip()
    def __call__(self, what, name='', data=b''):
        base, _, key = self.url.partition('?'); q = 'name=' + urllib.parse.quote(name, safe='') + '&' + (key or self.url.split('#')[1])
        try: r = urllib.request.urlopen(urllib.request.Request(base.split('#')[0].rstrip('/') + '/' + what + '?' + q, data=data, method='POST')); return r.status, r.read()
        except urllib.error.HTTPError as e: return e.code, e.read()
    def end(self): self.p.kill(); self.p.wait()
try:
    s = Server('app')
    r = s('cards'); ok('finds the card, and leaves out one without a backup', r[0] == 200 and good in r[1].decode().split('\n') and 'EMPTY' not in r[1].decode(), r)
    r = s('card', good); ok('reads it', r == (200, a), (r[0], r[1][:200]))
    r = s('cardput', good, b); ok('writes it', r[0] == 200 and rd(good) == b, (r[0], r[1][:200])); i = os.stat(good); ok('in its place: the same file', i.st_size == N and i.st_gid == GID and os.listdir(os.path.dirname(good)) == ['BACKUP.dat'])
    r = s('cardput', good, b[:-1]); ok('another size is refused', r[0] == 409 and b'another size' in r[1] and rd(good) == b, r)
    r = s('card', good.replace('MY CARD', 'LONG')); ok('a file too long is refused', r[0] == 409, (r[0], r[1][:100]))
    r = s('card', good.replace('MY CARD', 'EMPTY')); ok('no backup on the card', r[0] == 409 and b"isn't there" in r[1], r)
    for n in ('/etc/passwd', '../x', T + '/cards/../cards/MY CARD/FT5D/BACKUP/BACKUP.dat', T + '/cards/.x/FT5D/BACKUP/BACKUP.dat', T + '/cards/a\nb/FT5D/BACKUP/BACKUP.dat', good + '\n'): r = s('card', n); ok('no other file: ' + repr(n.replace(T, '')), r[0] == 409 and a[:20] not in r[1], r)
    ok('nothing of the card is left behind', not {'job', 'data', 'answer', 'answer.new'} - {'answer'} & set(os.listdir(W + '/Card')), os.listdir(W + '/Card')); ok('nobody else can look into the folder', os.stat(W + '/Card').st_mode & 0o77 == 0); s.end()
    s = Server('stranger'); r = s('cards'); ok('refused: says where to allow it', r[0] == 409 and b'Files and Folders' in r[1] and b'KITSUNE CPS SD Card' in r[1], r); r = s('card', good); ok('the same when reading', r[0] == 409 and b'Files and Folders' in r[1], r); r = s('cardput', good, a); ok('and writing', r[0] == 409 and b'Files and Folders' in r[1] and rd(good) == b, r); s.end()
    s = Server('silent', wait='2'); t = time.time(); r = s('cards'); ok('no answer: says so, and goes on', r[0] == 409 and b'choose Allow' in r[1] and time.time() - t < 6 and s('ping')[0] < 500, r); s.end()
    os.makedirs(T + '/free'); s = Server('silent', 'free'); r = s('cards'); ok('no card: an empty list, without the app', r == (200, b''), r); s.end()
finally: shutil.rmtree(T)
print('failed:', bad); sys.exit(bad > 0)
