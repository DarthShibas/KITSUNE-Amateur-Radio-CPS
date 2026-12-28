// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The KITSUNE Project
// Radtel RT-900 BT, the model with Bluetooth, with the firmware of its maker, V1.20P: 999 channels of 32 bytes, then the two VFOs, the
// settings and DTMF codes. The file is the radio's memory as CHIRP's .img files have it, with the calibration, which is never written.
// Layout and cable commands as published for this radio. There is no MIKA firmware for it so far, but its maker's can be put back on it: below.
(()=>{
'use strict';
const NCH=999,BL=64,SIZE=0xf280,SET=0x9000,DTM=0xa000,DEND=0xa140,CEND=0x7d00,o=i=>32*i;
const D=[...DCS,0o645].sort((a,b)=>a-b);
const bcd=(d,a)=>{let v=0;for(let k=3;k>=0;k--){const x=d[a+k];if((x&15)>9||x>>4>9)return 0;v=v*100+(x>>4)*10+(x&15)}return v},wbcd=(a,v)=>{for(let k=0;k<4;k++){const x=v%100;img[a+k]=Math.floor(x/10)<<4|x%10;v=Math.floor(v/100)}};
const can=f=>f>=1800000&&f<=100000000,air=f=>f>=10800000&&f<=13697500,sends=f=>f>=13600000&&f<=18000000||f>=20000000&&f<=26000000||f>=33000000&&f<=52000000;
const tin=v=>v===0||v===65535?'':v>=600?(v/10).toFixed(1):v<=D.length?tdec(0x2000|D[v-1]):v<=2*D.length?tdec(0x3000|D[v-D.length-1]):'';
const tout=s=>{const v=tenc(s||'');if(!v)return 0;const k=v>>12,x=v&4095;if(k===1)return x;const n=D.indexOf(x);return n<0?null:n+1+(k===3?D.length:0)};
const hasCh=i=>img[o(i)]!==255&&bcd(img,o(i))>0;
// Byte 14, bits 0 and 1: 0 High, 1 Medium, 2 Low, not in the order of the UV-13 Pro. Byte 15: 64 narrow, 8 busy lock, 4 scan, 2 AM
function getCh(i){const a=o(i),rx=bcd(img,a),tx=bcd(img,a+4),p=img[a+14]&3,f=img[a+15],am=!!(f&2)||air(rx);
 return{name:gname(a+20,12),rx,tx,perm:tx?0:1,mode:am?'AM':'FM',narrow:!!(f&64),rxt:tin(rd16(a+8)),txt:tin(rd16(a+10)),high:p===0||p===3,mid:p===1,scan:!!(f&4),busy:!!(f&8)}}
function setCh(i,c){const a=o(i),new_=!hasCh(i),was=new_?-1:bcd(img,a+4);if(new_){img.fill(0,a,a+16);img.fill(255,a+16,a+32)}
 const am=c.mode==='AM',amWas=!new_&&(!!(img[a+15]&2)||air(bcd(img,a)));wbcd(a,c.rx);
 if(c.perm===1||!c.tx)img.fill(255,a+4,a+8);else if(c.tx!==was)am?img.fill(255,a+4,a+8):wbcd(a+4,c.tx);	// nothing new on AM transmits
 wr16(a+8,tout(c.rxt)||0);wr16(a+10,tout(c.txt)||0);const p=c.high?0:c.mid?1:2;if(!(c.high&&(img[a+14]&3)===3))img[a+14]=img[a+14]&0xfc|p;
 img[a+15]=img[a+15]&0xb3|(c.narrow?64:0)|(c.busy?8:0)|(c.scan?4:0);if(!am)img[a+15]&=0xfd;else if(!amWas||!air(c.rx))img[a+15]|=2;	// the air band is AM without the bit too
 if(c.name!==gname(a+20,12))pname(a+20,12,c.name||'')}
const delCh=i=>wipe(o(i),32),dupCh=(i,j)=>{img.copyWithin(o(j),o(i),o(i)+32)};
const swapCh=(a,b)=>{const t=img.slice(o(a),o(a)+32);img.copyWithin(o(a),o(b),o(b)+32);img.set(t,o(b))};
/* ---------- files ---------- */
const looks=d=>{let bad=0,has=0;for(let i=0;i<NCH;i++)if(d[o(i)]!==255){can(bcd(d,o(i)))?has++:bad++}return bad<=2};
// CHIRP's .img, a backup made here, or a .bin that ends with the calibration
function parse(d){const ex=chirpNotes(d,0xf240,SIZE);if(d.length!==SIZE&&d.length!==0xf250&&!ex)return null;if(ex&&!/^RT-900/.test(ex.model||''))return null;
 const s=new Uint8Array(SIZE).fill(255);s.set(d.subarray(0,ex?Math.min(SIZE,mark(d)):Math.min(SIZE,d.length)));return looks(s)?{img:s,extra:ex}:null}
const mark=d=>{for(let i=0xf240;i<=SIZE;i++)if(MAGIC.every((m,k)=>d[i+k]===m))return i;return SIZE};
const build=m=>chirpFile(m,extra||{mem_extra:{},rclass:'RT900BT',vendor:'Radtel',model:'RT-900_BT',variant:'',chirp_version:'next-20261120'});
/* ---------- settings ---------- */
// heading, rows: name, byte behind 0x9000, choices (0: on or off), then the lowest bit and the number of bits if it isn't the whole byte
const L=t=>t.map((x,i)=>[i,x]),each=(a,b,f)=>[...Array(b-a+1).keys()].map(k=>[k+a,f(k+a)]),SHOW=L(['Name','Frequency','Channel number']),MODE=L(['Frequency','Channel']);
const SETS=[['Receiving',[['Squelch',0,[[0,'0 (open)'],...each(1,9,i=>i)]],['Scan resumes',10,[[1,'After the signal'],[0,'After some seconds'],[2,'Never: stays on a signal']]],['Dual watch',4,0],['One side on the screen, with dual watch off',0x24,0],['Side A shows',26,MODE,0,1],['Side B shows',26,MODE,4,1],['Noise reduction',0x31,0],['FM broadcast switched off',25,0]]],
 ['Transmitting',[['Time limit',5,[[0,'Off'],...each(1,5,i=>i*15+' s')]],['PTT transmits on',0x13,[[0,'The selected side'],[1,'Always A'],[2,'Always B']]],['Busy lock in the VFO',15,0],['VOX',2,[[0,'Off'],...each(1,9,i=>i+' of 9')]],['VOX ends after',32,each(0,15,i=>(i+5)*100+' ms')],['Quiet tail',20,0],['Roger beep',23,L(['Off','Beep','1200 Hz tone'])],['Repeater tail',21,[[0,'Off'],...each(1,10,i=>i*100+' ms')]],['Repeater tail, delay',22,[[0,'Off'],...each(1,10,i=>i*100+' ms')]],['Repeater tone burst',0x1e,L(['1000 Hz','1450 Hz','1750 Hz','2100 Hz'])],['DTMF ID is sent',11,L(['Never','At the start','At the end','Both'])],['DTMF ID, delay',12,L(['None','100 ms','200 ms','400 ms','600 ms','800 ms','1000 ms'])],['DTMF heard while sending',9,L(['Off','Keys','ID','Keys and ID'])]]],
 ['Sounds',[['Startup beep',null],['Key beep',6,0],['Voice prompts',7,0],['Language',8,L(['English','Chinese'])]]],
 ['Screen',[['Light goes off after',3,L(['Always on','5 s','10 s','15 s','20 s','30 s','1 min','2 min','3 min'])],['Channels on side A show',13,SHOW],['Channels on side B show',14,SHOW],['Menu closes after',33,[...each(0,9,i=>(i+1)*5+' s'),[10,'1 min']]],['Start picture',28,L(['Logo','Battery voltage'])]]],
 ['Radio',[['Keys lock by themselves',16,L(['Off','After 5 s','After 10 s','After 15 s'])],['Keys are locked now',27,0],['Battery saver',1,L(['Off','Normal','Super','Deep'])],['Bluetooth',0x1d,0],['Alarm',17,L(['Sounds here only','Sends a tone','Sends a code'])],['Alarm is heard here',18,0],['A tone that was found is saved for',41,L(['Both','Transmitting','Receiving'])]]]];
const KEYS=L(['FM broadcast','Power','Scan','Search for a frequency','Weather','Alarm (SOS)','AM or FM','Bluetooth']);
const BTNS=[['Side key 1 (PF2)',0x2a,0x2b],['Side key 2 (PF3)',0x2c,'Not known']];
const at=r=>[SET+r[1],r[3]||0,r[4]||8],gbit=([a,l,n],m=img)=>m[a]>>l&(1<<n)-1,pbit=([a,l,n],v)=>{const k=(1<<n)-1<<l;img[a]=img[a]&~k|v<<l&k};
const hasSet=()=>!blank(SET,BL),none=(m,h)=>page(m,el('h2',{textContent:h}),el('p',{textContent:'This file has no radio settings in it. Read the radio first.'}));
const pickOf=(v,c,to)=>sl(v,c.some(([k])=>k===v)?c:[[v,`as on the radio (${v})`],...c],to);
function ctl(r){if(r[1]===null)return noSound('No switch: none is known in its maker’s firmware');const w=at(r),v=gbit(w),to=x=>{pbit(w,+x);touch();draw()};
 return r[2]?pickOf(v,r[2],to):el('input',{type:'checkbox',checked:v===1,onchange(e){to(e.target.checked?1:0)}})}
function settings(m){if(!hasSet())return none(m,'Settings');
 page(m,...SETS.flatMap(([h,R])=>[el('h2',{textContent:h}),el('fieldset',{},...R.flatMap(r=>field(r[0],ctl(r))))]),
  el('p',{className:'note',textContent:'Power, width, tones and busy lock belong to a channel. The DTMF codes are kept as they are. The FM stations can’t be changed here: where the maker’s firmware keeps them isn’t known.'}),
  el('p',{className:'note',textContent:'Write radio sends the settings together with the channels.'}))}
function buttons(m){if(!hasSet())return none(m,'Buttons');
 page(m,el('h2',{textContent:'Buttons'}),keygrid(BTNS,b=>pickOf(img[SET+b],KEYS,v=>{img[SET+b]=+v;touch();draw()})),
  el('p',{className:'note',textContent:'The radio keeps its maker’s firmware, so only its side keys can be changed, and only to what is in these lists. As on MIKA and KITSUNE radios: Power on side key 1 and Weather on side key 2. Spectrum and Monitor aren’t in its lists.'}))}
/* ---------- cable ---------- */
const chars=s=>[...s].map(c=>c.charCodeAt(0)),HI=chars('PROGRAMBT80U'),GO=[...chars('SEND '),1,1,...Array(18).fill(0)],XO=[0x43,0x4f,0x20,0x37];
// Blocks travel scrambled, the same step both ways, but not the calibration
const mix=b=>b.map((x,i)=>{const k=XO[i&3];return k===32||x===0||x===255||x===k||x===(k^255)?x:x^k});
const LOST='No answer from the radio. Switch it off, push the plug all the way in, switch it on and wait until it shows its frequencies.';
// It answers with the bands it covers: 136 (or 100) to 180, 400 to 520, 200 to 260 and 330 to 400 MHz. Its relatives RT-900 without Bluetooth, RT-910 BT and GS-10B say the same
const BANDS=/^01(36|00)0180040005200200026001033004$/,hex=b=>[...b].map(x=>x.toString(16).padStart(2,'0')).join('');
let other=false;
async function knock(){other=false;const r=await xf(HI,1,900,true);if(r[0]!==6)return false;await nap(60);const F=await xf([0x46],16,1000,true);if(F.length<16)return false;
 if(!BANDS.test(hex(F))){other=true;throw new Err(`This radio answers in another way than an RT-900 BT with firmware V1.20P. Its memory may be laid out differently, so it is left alone. Nothing was changed.\n\nMenu 49 of the radio shows its version. Its answer: ${hex(F)}`)}
 return(await xf(GO,1,1500))[0]===6}
const open=p=>api('/open?baud=57600&port='+encodeURIComponent(p));
async function hello(p){await open(p);for(let t=0;t<8;t++){if(stop)throw new Err('');if(await knock())return;await nap(400)}throw new Err(LOST)}
// E ends the programming mode; the radio starts again after it
const bye=async()=>{try{await xf([0x45],0,1)}catch(e){}try{await api('/close')}catch(e){}};
async function who(p){await open(p);for(let t=0;t<3;t++){if(stop)throw new Err('');try{if(await knock()){await bye();return{fw:''}}}catch(e){if(other){await bye();return null}throw e}await nap(300)}return null}
const again=async n=>{for(let t=0;t<n;t++){if(stop)throw new Err('');if(await knock())return true;await nap(600)}return false};
async function rd(a){const h=[0x52,a>>8,a&255,BL];for(let t=0;t<4;t++){const r=await xf(h,BL+4,1200,true);if(r.length===BL+4&&h.every((x,i)=>x===r[i]))return a>=0xf000?r.slice(4):mix(r.slice(4));await nap(500);await again(3)}
 throw new Err('The radio stopped answering. Switch it off and on, push the plug all the way in and try again.')}
async function readAll(name,f0,f1){const d=new Uint8Array(SIZE);for(let a=0;a<SIZE;a+=BL){if(stop)throw new Err('');if(!(a&0x1ff))step(name,f0+(f1-f0)*a/SIZE);d.set(await rd(a),a)}
 if(!looks(d))throw new Err('What the radio sent doesn’t look like an RT-900 BT’s memory, so it is left alone.');return d}
// All of it, in order: a channel block that isn't sent is erased by this firmware. Not the hidden mode at 0xd000, and never the calibration
const OUT=[...Array(CEND/BL).keys()].map(k=>k*BL).concat(0x8000,SET,...[...Array((DEND-DTM)/BL).keys()].map(k=>DTM+k*BL));
async function put(d,f0,f1){for(let k=0;k<OUT.length;k++){const a=OUT[k];if(!(k&7))step('Writing… Don’t touch the cable.',f0+(f1-f0)*k/OUT.length);const r=await xf([0x57,a>>8,a&255,BL,...mix(d.slice(a,a+BL))],1,8000,true);
  if(r[0]!==6)throw new Err('The radio didn’t confirm a block, so its memory is incomplete now. Switch it off and on and choose Write radio again. Backups… at the top has the copy from just before.')}
 // It takes the new memory over when it starts again, so what is checked afterwards is what stays
 step('The radio starts again…',f1);await xf([0x45],0,1);await nap(2500);if(!await again(15))throw new Err('Everything was sent, but the radio didn’t answer after it started again, so it couldn’t be checked. Switch it off and on, then choose Write radio once more: if all is well, it says that there is nothing to write.')}
// Channels, settings, buttons and DTMF codes come from the file; the VFOs, and what isn't known, stay as they are on the radio
const KNOWN=[...SETS.flatMap(([,R])=>R).filter(r=>r[1]!==null).map(at),...BTNS.flatMap(b=>b.slice(1)).filter(b=>typeof b==='number').map(b=>[SET+b,0,8])];
function plan(old){const want=old.slice();want.set(img.subarray(0,o(NCH)));if(hasSet()){for(const[a,l,n]of KNOWN){const k=(1<<n)-1<<l;want[a]=want[a]&~k|img[a]&k}if(!blank(DTM,DEND-DTM))want.set(img.subarray(DTM,DEND),DTM)}
 const same=(a,b,x,y)=>{for(let i=x;i<y;i++)if(a[i]!==b[i])return false;return true},eq=b=>same(want,b,0,o(NCH))&&same(want,b,DTM,DEND)&&KNOWN.every(w=>gbit(w,want)===gbit(w,b));
 return eq(old)?[]:[{name:'Channels and settings',size:SIZE,write:(a,b)=>put(want,a,b),good:eq}]}
/* ---------- the maker's firmware, from a file its owner has ---------- */
// How the radio takes it: docs/hardware.md in MIKA-RT-900-BT. An update file has the whole firmware six times, for chips that are divided in different ways,
// and small loaders. The radio's update mode fetches one of those, the loader fetches the rest and writes only what is different
const CRCS=new Uint16Array(256).map((_,i)=>{let c=i<<8;for(let k=0;k<8;k++)c=c<<1^(c&0x8000?0x1021:0);return c}),crc=b=>{let c=0;for(let i=0;i<b.length;i++)c=(c<<8^CRCS[c>>8^b[i]])&0xffff;return c};
const le=(d,o,n=4)=>{let v=0;for(let k=n-1;k>=0;k--)v=v*256+d[o+k];return v},txt=(d,o)=>{let s='';for(;d[o];o++)s+=String.fromCharCode(d[o]);return s},four=v=>[v&255,v>>8&255,v>>16&255,v>>>24];
// Radtel scrambles two of three blocks of its file with four letters. The chip's own scrambling is a running key that starts again every n bytes, in the program with the address in it
const LETTERS=[null,chars('KDHT'),chars('RBGI')],unmask=f=>{const r=f.slice(),N=Math.ceil(f.length/1024);for(let b=2;b<N-2;b++){const w=LETTERS[b%3];if(w)for(let i=b*1024;i<b*1024+1024;i++){const x=r[i],k=w[i&3];if(x&&x!==255&&x!==k&&x!==(k^255))r[i]=x^k}}return r};
const clear=(d,key,n,addr)=>{const r=d.slice();for(let o=0;o<r.length;o+=n)for(let i=o,k=addr?(key^o>>2)&0xffff:key;i<o+n&&i<r.length;i++){r[i]^=k;k=(k<<1^(k&0x8000?0x1021:0))&0xffff}return r};
function firmware(file){const no=t=>{throw new Err(t)},WRONG='This isn’t an update file for the RT-900 BT. The right one comes from Radtel’s page for this radio, and its name ends with .anc. If the download is packed, unpack it first.',BROKEN='This is an update file for this kind of radio, but it is damaged or not complete. Download it again.';
 if(file.length<1000000||file.length>8000000)no(WRONG);const d=unmask(file),h=clear(d.slice(0,64),0xffff,64),P={};if(crc(h.subarray(2))!==le(h,0,2)||txt(h,16)!=='AC695X')no(WRONG);if(le(h,4)!==d.length)no(BROKEN);
 for(let i=0;i<le(h,8,2);i++){const e=clear(d.slice(64+80*i,144+80*i),0xffff,80),n=txt(e,64),a=le(e,8),l=le(e,12);if(/^(flash\d*|ota)\.bin$/.test(n)){if(a+l>d.length||crc(d.subarray(a,a+l))!==le(e,4))no(BROKEN);P[n]=[a,l]}}
 const list=(b,o,n)=>{const L={};for(let i=0;i<n&&o+32*i+32<=b.length;i++){const e=b.subarray(o+32*i,o+32*i+32);if(crc(e.subarray(2))!==le(e,0,2))break;L[txt(e,16)]=[le(e,4),le(e,8),le(e,2,2)]}return L};
 const O=P['ota.bin'],F=P['flash.bin'];if(!O||!F)no(BROKEN);const l=list(d,O[0],32)['uart_user.bin'];if(!l||crc(d.subarray(O[0]+l[0],O[0]+l[0]+l[1]))!==l[2])no(BROKEN);
 // The program in the first of the six, to see what it is. Another key means another radio
 const top=list(clear(d.slice(F[0],F[0]+512),0xffff,32),32,8)['app_dir_head'];if(!top)no(BROKEN);const A=clear(d.slice(F[0]+top[0],F[0]+F[1]),0xc70f,32,true),a=list(A,32,8)['app.bin'];if(!a)no('This update file is for another radio: it is locked with another key than the RT-900 BT has.');
 const app=A.subarray(a[0],a[0]+a[1]);if(crc(app)!==a[2])no(BROKEN);const t=new TextDecoder('latin1').decode(app),v=(/V\d\.\d\d[A-Z]?(?=\0)/.exec(t)||[])[0],hw=(/V\d\.\d[A-Z](?=\0)/.exec(t)||[])[0];
 if(!t.includes('PROGRAMBT80U')||!v)no(WRONG);if(hw!=='V1.1B')no(`This firmware is ${v} for the hardware ${hw||'of another model'}. This program only knows radios with hardware V1.1B; menu 49 of yours shows which one it has.`);
 return{d,name:`Radtel ${v}`,loader:[O[0]+l[0],l[1]],say:`This is Radtel’s firmware ${v} for the RT-900 BT with hardware ${hw}. The file is complete.${v==='V1.20P'?'':'\n\nThis program was made for V1.20P. With another version it may not be able to read and write your channels.'}`}}
// The radio asks and this program answers: AA 55, the length, a command with its data, a checksum. 1 is a call and the speed, 2 a piece of the file, 4 how much
// it will be, 5 still there, 3 the end with an error number. 6 wakes the update mode
const pack=p=>{const n=p.length,b=new Uint8Array(n+6);b.set([0xaa,0x55,n&255,n>>8]);b.set(p,4);const c=crc(b.subarray(0,n+4));b[n+4]=c&255;b[n+5]=c>>8;return b};
let rest=[],most=32;	// most: the longest message that makes sense
async function get(ms,out){for(const end=Date.now()+ms;;){let need=7;while(rest.length){const i=rest.indexOf(0xaa);if(i){rest=i<0?[]:rest.slice(i);continue}if(rest.length>1&&rest[1]!==0x55){rest=rest.slice(1);continue}if(rest.length<4){need=7-rest.length;break}
   const n=rest[2]|rest[3]<<8;if(!n||n>most){rest=rest.slice(1);continue}if(rest.length<n+6){need=n+6-rest.length;break}const p=rest.slice(4,n+4),good=crc(rest.slice(0,n+4))===(rest[n+4]|rest[n+5]<<8);rest=rest.slice(good?n+6:1);if(good)return p}
  const left=end-Date.now();if(left<=0&&!out)return null;rest.push(...await xf(out||[],need,Math.max(1,left)));out=null}}
// 57600 as for the channels. Each time the loader has to start again, it gets a slower speed; it always calls at 9600
const FASTER=[57600,57600,38400,19200,9600,9600],PASSES=[131,135,136,141];
const AGAIN='The radio can be repaired, as often as needed. Pull the plug out, and switch the radio off and on without holding a key. If it starts, it still has a firmware that works, and you can begin again. If the screen stays empty, its update loader is waiting for the file: choose Radtel’s file again, and “The radio doesn’t start…” when the program wants to check the radio.';
async function install(f,p){const at=b=>{rest=[];most=32;return api(`/open?baud=${b}&port=`+encodeURIComponent(p))},piece=m=>{const a=le(m,1),n=Math.min(le(m,5),4096),r=new Uint8Array(n+9);r.set(m.slice(0,9));r.set(f.d.subarray(a,a+n),9);return pack(r)},KB=n=>Math.round(n/1024).toLocaleString();
 step('Looking for the radio in its update mode…',0);await at(9600);
 // The loader of an update that broke off calls by itself, about once a second. The update mode waits until it hears something
 let m=await get(3000),loader=!!m;for(let t=0;t<30&&!m;t++){if(stop)throw new Err('');m=await get(700,pack([6]))}
 if(!m)throw new Err('No radio in its update mode. Nothing was changed.\n\nPull the plug out of the radio and switch it off. Hold both keys under PTT, the orange one and the one below it, and switch it on. When the screen shows UPDATE…, push the plug in, all the way, and choose Radtel’s file again.');
 if(!loader){let asked=false,out=pack([1,...four(9600)]),lost=0;	// it stays at 9600: Radtel’s own updater takes 10000 here, but the loader calls at 9600 all the same
  for(;;){if(stop)throw new Err('');m=await get(asked?9000:2500,out);out=null;
   if(!m){if(++lost>(asked?2:8))throw new Err('The radio stopped asking for its update loader. Its firmware was not changed: switch it off and on, and it works as before.');if(!asked)out=pack([1,...four(9600)]);continue}
   if(m[0]===2){asked=true;lost=0;const k=(le(m,1)-f.loader[0])/f.loader[1];step('Sending the update loader. The radio still has its old firmware…',.03+.25*Math.min(1,Math.max(0,k)));out=piece(m)}
   else if(m[0]===3)throw new Err(m[1]===1?'The radio refused this file: it is locked with another key than this radio has. Nothing was changed. Switch the radio off and on.':`The radio refused this file (number ${m[1]}). Nothing was changed. Switch it off and on, and it works as before.`);
   else if(m[0]===1){if(asked)break;for(const z=Date.now()+4500;m&&m[0]===1&&Date.now()<z;)m=await get(z-Date.now());if(m&&m[0]===2){asked=true;out=piece(m)}else break}}}	// not yet asked: it was the loader after all, so let it start again
 $('#db').replaceChildren();	// no way to stop from here on
 try{for(const s of FASTER){for(let t=0;!m||m[0]!==1;t++){if(t>9)throw new Err('The radio stopped answering.');step('Waiting for the radio’s update loader…',.3);m=await get(3000)}
   await xf(pack([1,...four(s)]),0,1);if(s!==9600){await nap(40);await at(s)}
   let total=0,sent=0,out=null,r=null,heard=false;while(r===null&&(m=await get(heard?12000:2500,out))){heard=true;out=null;
    if(m[0]===1)out=pack([1,...four(s)]);else if(m[0]===2){out=piece(m);sent+=le(m,5);if(total)step(`Writing, ${KB(Math.min(sent,total))} of ${KB(total)} KB. Don’t touch the radio or the cable…`,.3+.69*Math.min(1,sent/total))}
    else if(m[0]===4){total=le(m,1);sent=0;out=pack([4])}else if(m[0]===3){await xf(pack([3]),0,1);r=m[1]}else out=pack([m[0]])}
   if(r===0){step('Finished',1);return total?`${f.name} is on the radio. It starts with it by itself; if it doesn’t, switch it off and on. Menu 49 shows the version.`:`The radio had exactly this firmware already, so nothing had to be written. Everything else worked, from the Mac to the radio’s update loader and back.\n\nIt starts again by itself; if it doesn’t, switch it off and on.`}
   if(r===1)throw new Err('The radio refused this file: it is locked with another key than this radio has.');if(r!==null&&!PASSES.includes(r))throw new Err(`The radio’s update loader refused this file (number ${r}).`);
   m=null;await at(9600)}
  throw new Err('The radio’s update loader started again and again.')}catch(e){throw new Err((e instanceof Err?e.message:'Something unexpected happened: '+e.message)+'\n\n'+AGAIN)}}
/* ---------- test programs ---------- */
// The update mode starts whatever program a file has where the loader of an update would be, from the memory. A test program is such a file with nothing else in it:
// no image of a firmware, so nothing on the radio can be replaced by it. Made by source/pack.py of MIKA-RT-900-BT
function testFile(d){const no=()=>{throw new Err('This isn’t a test program for the RT-900 BT, or it is damaged.')};if(d.length<0x420||d.length>40000)no();const h=clear(d.slice(0,64),0xffff,64),P={};if(crc(h.subarray(2))!==le(h,0,2)||txt(h,16)!=='AC695X'||le(h,4)!==d.length||le(h,8,2)!==2)no();
 for(let i=0;i<2;i++){const e=clear(d.slice(64+80*i,144+80*i),0xffff,80),a=le(e,8),l=le(e,12);if(crc(e.subarray(2))!==le(e,0,2)||a+l>d.length||crc(d.subarray(a,a+l))!==le(e,4))no();P[txt(e,64)]=[a,l]}
 const O=P['ota.bin'],T=P['mika.txt'];if(!O||!T||O[1]<70)no();const e=d.subarray(O[0],O[0]+32),a=O[0]+le(e,4),l=le(e,8),t=new TextDecoder().decode(d.subarray(T[0],T[0]+T[1])).trim();if(crc(e.subarray(2))!==le(e,0,2)||txt(e,16)!=='uart_user.bin'||a+l>O[0]+O[1]||crc(d.subarray(a,a+l))!==le(e,2,2)||!/^MIKA .* RT-900 BT$/.test(t))no();
 return{d,name:t,loader:[a,l]}}
// Hands the program to the update mode, then gives every line the radio sends to line(text). ends() says when to stop listening
async function tryOut(f,p,line,ends){rest=[];await api('/open?baud=9600&port='+encodeURIComponent(p));most=32;step('Looking for the radio in its update mode…',0);
 let m=await get(3000);if(m&&m[0]===1)throw new Err('This radio is waiting for the rest of an update. Put Radtel’s firmware on it first, with “The radio doesn’t start…”. Nothing was changed.');
 for(let t=0;t<30&&!m;t++){if(stop)throw new Err('');m=await get(700,pack([6]))}
 if(!m)throw new Err('No radio in its update mode. Nothing was changed.\n\nPull the plug out of the radio and switch it off. Hold both keys under PTT, the orange one and the one below it, and switch it on. When the screen shows UPDATE…, push the plug in, all the way, and try again.');
 let out=pack([1,...four(9600)]),asked=false,lost=0;most=90;
 for(;;){if(stop&&!asked)throw new Err('');m=await get(asked?8000:2500,out);out=null;
  if(!m){if(asked)throw new Err('The radio took the program, but nothing was heard from it. Look at its screen, and tell what it shows.\n\nSwitch the radio off and on: Radtel’s firmware is still there.');if(++lost>8)throw new Err('The radio didn’t ask for the program. Nothing was changed: switch it off and on.');out=pack([1,...four(9600)]);continue}
  if(m[0]===77)break;if(m[0]===3)throw new Err(`The radio refused this program (number ${m[1]}). Nothing was changed. Switch it off and on.`);
  if(m[0]===2){asked=true;$('#db').replaceChildren();const a=le(m,1),n=Math.min(le(m,5),4096),r=new Uint8Array(n+9);r.set(m.slice(0,9));r.set(f.d.subarray(a,a+n),9);step('Sending the program…',.05+.9*Math.min(1,Math.max(0,(a-f.loader[0])/f.loader[1])));out=pack(r)}}
 const told=m=>{if(m&&m[0]===77&&m.length>2)line(new TextDecoder().decode(new Uint8Array(m.slice(1))))};told(m);for(let next=0;!ends();){const ping=Date.now()>next;if(ping)next=Date.now()+2000;told(await get(400,ping?pack([77,80]):null))}}
addRadio({id:'rt900bt',name:'Radtel RT-900 BT',short:'RT-900 BT',nch:NCH,nameLen:12,ext:'.img',accept:'.img,.bin',setWord:'',modes:[['FM','FM'],['AM','AM']],tabs:{Settings:settings,Buttons:buttons},
 startText:'For the model with Bluetooth and its maker’s firmware V1.20P. Opens the .img files CHIRP saves for it. Files saved here open in CHIRP too.',
 startNote:'Switch the radio on normally and plug in the cable. No keys to hold.',fileHint:'An RT-900 BT .img file starts at 62,080 bytes. The .dat files of Radtel’s own program can’t be opened.',
 how:'Switch the radio on normally, set the volume low and push the plug all the way in. No keys to hold.',after:'If the radio doesn’t start again by itself, switch it off and on.',
 blank(){return new Uint8Array(SIZE).fill(255)},parse,build,summary:()=>`${all(NCH,hasCh).length} channels.`,
 hasCh,getCh,setCh,delCh,swapCh,dupCh,sets:()=>[],names:()=>['',''],byName(){},dmrRows:()=>[],
 side(c,up){return[el('fieldset',{},...field('Busy lock',el('input',{type:'checkbox',checked:!!c.busy,onchange(e){c.busy=e.target.checked;up()}})))]},
 notes(c){const n=[],t=c.perm===1?0:c.tx;if(tout(c.rxt)===null||tout(c.txt)===null)n.push('This radio doesn’t have that DCS code.');if(!can(c.rx))n.push('Outside what this radio can receive.');else if(c.rx>52000000)n.push('Above 520 MHz the radio receives only in its hidden wide mode.');
  if(air(c.rx)&&c.mode!=='AM')n.push('The air band is AM.');if(c.mode==='AM'&&t)n.push('This AM channel still has a transmit frequency: set Allow to Receive only.');
  if(t&&c.mode!=='AM'&&!sends(t))n.push('The radio names 136 to 180, 200 to 260 and 330 to 520 MHz as its bands. Whether it transmits here isn’t known.');
  if(t>46755000&&t<46772500&&t%2500===1250)n.push('GMRS 8 to 14 allows half a watt and narrow only. The maker’s firmware doesn’t see to that, and Low is about 1 W.');return n},
 fit(c){if(!['FM','AM'].includes(c.mode))return c.mode+', which this radio can’t do';if(!can(c.rx))return'outside this radio’s range';if(tout(c.rxt)===null||tout(c.txt)===null)return'a tone this radio doesn’t have';return{...c,name:plain(c.name).slice(0,12).trimEnd()}},
 picker:()=>({el:null,say:'Names are cut to 12 characters.',done(){}}),
 problems:()=>[],askWrite:async()=>'all',who,hello,bye,readAll,plan,
 memory:{size:SIZE,unit:BL,read:i=>rd(i*BL),why:'Do this once, before you change anything. It holds the calibration, which is unique to your radio.',say:'This reads channels, settings, DTMF codes and the calibration. The firmware isn’t in it.'},
 noFw:'There is no MIKA firmware for this radio so far. Its processor is a different kind from the one in the RT-900 without Bluetooth: never install firmware for that model.',
 mk:{by:'Radtel',read:firmware,write:install,
  about:['This puts the firmware that Radtel made on the radio, from the file you have from them: to repair it, or to go back to it one day. The program has no copy, because the file belongs to Radtel. It is on their page for the RT-900 BT, and its name ends with .anc. If the download is packed, unpack it first.',
   'It is for radios with hardware V1.1B; menu 49 shows it. Channels, settings and calibration are in another chip, which this doesn’t write to. Make the backup in step 1 all the same.',
   'Tried with Radtel’s own update programs, run on a computer, also with the power cut off in the middle, 76 times at different moments. On a real radio that had this version already the whole way worked, and nothing had to be written.'],
  steps:['Charge the battery. Switch the radio on normally, push the plug in and choose Radtel’s file. The program checks the file, then the radio.','When it says so, pull the plug out of the radio and switch it off. Hold both keys under PTT, the orange one and the one below it, and switch it on. Let go when the screen shows UPDATE…','Only now push the plug in, all the way, and choose Continue. Don’t touch the radio or the cable until the program says that it is finished: after about half a minute if the radio has this version already, after about three minutes if not.'],
  how:'1. Pull the plug out of the radio and switch it off.\n2. Hold both keys under PTT, the orange one and the one below it, and switch it on. Let go when the screen shows UPDATE…\n3. Push the plug in, all the way, and choose Continue.\n\nThen don’t touch the radio or the cable until it says that it is finished.',
  dark:'1. Pull the plug out of the radio. Switch it off, and on again without holding a key. The screen stays empty.\n2. Push the plug in, all the way, and choose Continue.\n\nThen don’t touch the radio or the cable until it says that it is finished.',
  back:'The radio can be repaired. It writes the first part of its firmware last. Until then it starts its update loader when it is switched on: the screen stays empty, and the loader waits for the file. Choose Radtel’s file again, and when the program wants to check the radio, “The radio doesn’t start…”. One moment isn’t covered: if the power fails in the last thousandth of a second or so, while that first part is written, the cable can’t repair it. Pulling the plug can’t do that, an empty battery could. So charge it first.'},
 lab:{id:'rt900bttest',read:testFile,run:tryOut,
  about:['MIKA for this radio is only beginning. Small test programs find out how the radio is built. Whoever has an RT-900 BT can try them; nobody has to.',
   'A test program runs from the radio’s memory. It never transmits, and it replaces nothing: switch the radio off and on, and Radtel’s firmware is back as it was. The radio gets it through its update mode.',
   'What the radio finds appears here, as lines of text. There is nothing personal in them: no channels, no settings and no frequencies.'],
  how:'1. Pull the plug out of the radio and switch it off.\n2. Hold both keys under PTT, the orange one and the one below it, and switch it on. Let go when the screen shows UPDATE…\n3. Push the plug in, all the way, and choose Continue.'},
 help:[['Changing channels on an RT-900 BT','Switch the radio on normally, then Read radio, edit, Write radio. The whole memory is sent each time, so don’t touch the cable until it is finished.','This is for the model with Bluetooth and firmware V1.20P with 999 channels; menu 49 shows the version. The program asks the radio which bands it covers and leaves radios with other bands alone.','The RT-900 without Bluetooth, the RT-910 BT and the Radioddity GS-10B give the same answer, so the program can’t tell them from yours. Don’t use this page for them: their channels and side keys are laid out differently in places.','It works through the cable, not through Bluetooth.','The calibration is in the backup, but it is never written. The radio keeps its maker’s firmware, so the buttons and menus of MIKA and KITSUNE are not on it.'],['Radtel’s firmware','The Firmware page can put Radtel’s firmware back on the radio, from Radtel’s own file. If that breaks off, the screen stays empty, but the radio waits for the file and can be repaired in the same way.'],['Files','.img files are CHIRP’s: open them here, and open files saved here in CHIRP as Radtel RT-900_BT.']],
});
})();
