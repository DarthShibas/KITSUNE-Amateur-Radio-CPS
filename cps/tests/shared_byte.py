# Every known setting of the UV-13 Pro, UV-5RX3, RT-900 BT, TD-M8S, TD-V2, QRZ-1, TD-H8 and RT-470X reaches what is written, also when several share a byte. shared_byte.py; no radio, no files
import os, subprocess, sys
from playwright.sync_api import sync_playwright
C = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); bad = 0
S = subprocess.Popen(['perl', C + '/server.pl'], env={**os.environ, 'KITSUNE_NO_OPEN': '1', 'KITSUNE_PORTS': '', 'KITSUNE_UPDATES': '/tmp/kshared'}, stdout=subprocess.PIPE, text=True); url = S.stdout.readline().strip()
SETUP = {'rt470x': 'img.fill(0,0x9000,0x9040);img.fill(0,0xa000,0xa140);img.fill(0,0xb000,0xb300)', 'uv13pro': 'img.fill(0,0x8040,0x8380)', 'uv5rx3': 'img.fill(0,0xc88,0xf48);img.fill(65,0x1808,0x1908);img.set([1,1,0x36,2,0x60,1,4,0,5,0x20,0],0x1908)', 'rt900bt': 'img.fill(0,0x9000,0x9040)', 'tdm8s': 'img.fill(0,0x2b0,0x2c8)', 'tdv2': 'img.fill(0,0x2b0,0x2c0);img.fill(0,0x3c0,0x3c8)', 'qrz1': 'img.fill(0,0x1140,0x1180)', 'tdh8': 'img.fill(0,0xca8,0xcb8);img.fill(0,0x1b38,0x1cd0);img.fill(0,0x1e28,0x1f08)'}
JS = """async()=>{const old=img.slice();document.querySelectorAll('nav button').forEach(b=>b.textContent==='Settings'&&b.click());
 const n=document.querySelectorAll('.page input[type=checkbox],.page select').length;for(let i=0;i<n;i++){const e=document.querySelectorAll('.page input[type=checkbox],.page select')[i];if(e.type==='checkbox')e.click();else{const o=[...e.options].find(o=>o.value!==e.value);e.value=o.value;e.onchange()}}
 const want=img.slice(),plan=R.plan(old);return{n,changed:want.reduce((s,v,i)=>s+(v!==old[i]),0),good:plan.length===1&&plan[0].good(want)}}"""
try:
    with sync_playwright() as P:
        b = P.chromium.launch(executable_path='/usr/bin/google-chrome'); g = b.new_page(); g.goto(url); g.wait_for_selector('.empty')
        for r, s in SETUP.items():
            g.evaluate('dirty=false'); g.select_option('#radio', r); g.evaluate("()=>{empty();setCh(0,{...newCh(),name:'A',rx:44600000,tx:44600000});%s;draw()}" % s); q = g.evaluate(JS); ok = q['good'] and q['n'] > 8; bad += not ok; print('ok  ' if ok else 'BAD ', r, q)
        b.close()
finally: S.kill()
sys.exit(bad > 0)
