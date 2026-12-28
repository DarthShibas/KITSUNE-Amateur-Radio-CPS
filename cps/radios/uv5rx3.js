// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The KITSUNE Project
// Baofeng (Radioddity) UV-5RX3, the UV-5R with 1.25 m, with the firmware of its maker: 128 channels of 16 bytes, their names, DTMF codes, settings, both
// VFOs, then the upper block with the start text, squelch steps and band limits. The file is what CHIRP's .img files have: 8 bytes of the radio's answer first,
// so an address here is 8 higher than on the radio, and from 0x1808 on it is the upper block, which the radio has at 0x1ec0.
// Layout and cable commands as published for the UV-5R, and compared with what its maker's program (2.7) reads and writes. There is no KITSUNE firmware for it.
(()=>{
'use strict';
const NCH=128,SIZE=0x1948,UP=0x1808,SET=0xe28,PID=0xb08,ANI=0xc88,VFO=[0xf10,0xf30],TXT=0x1828,TAG=0x1838,LIM=0x1908,o=i=>8+16*i,nm=i=>0x1008+16*i;
const there=a=>a<UP?a-8:a-UP+0x1ec0;	// where a byte of the file is on the radio
const D=[...DCS,0o645].sort((a,b)=>a-b);
const bcd=(d,a)=>{let v=0;for(let k=3;k>=0;k--){const x=d[a+k];if((x&15)>9||x>>4>9)return 0;v=v*100+(x>>4)*10+(x&15)}return v},wbcd=(a,v)=>{for(let k=0;k<4;k++){const x=v%100;img[a+k]=Math.floor(x/10)<<4|x%10;v=Math.floor(v/100)}};
const RX=[[13600000,17400000],[20000000,26000000],[40000000,52000000]],can=f=>RX.some(([a,b])=>f>=a&&f<=b);
const tin=v=>v===0||v===65535?'':v>=600?(v/10).toFixed(1):v<=D.length?tdec(0x2000|D[v-1]):v<=2*D.length?tdec(0x3000|D[v-D.length-1]):'';
const tout=s=>{const v=tenc(s||'');if(!v)return 0;const k=v>>12,x=v&4095;if(k===1)return x;const n=D.indexOf(x);return n<0?null:n+1+(k===3?D.length:0)};
const wtone=(a,t)=>{if(tin(rd16(a))!==(t||''))wr16(a,tout(t)||0)};
// Names: 7 letters; one that is just too long loses its spaces first, so that GMRS 15R stays apart from GMRS 15. The maker's program may leave an empty place in the middle. The radio is made for capitals
const name7=(a,d=img)=>[...d.subarray(a,a+7)].map(x=>x>32&&x<127?String.fromCharCode(x):' ').join('').trimEnd(),caps=s=>{s=plain(s||'').toUpperCase().trim();const t=s.replace(/ /g,'');return(s.length>7&&t.length<8?t:s).slice(0,7).trimEnd()};
const hasCh=i=>img[o(i)]!==255&&bcd(img,o(i))>0;
// Byte 12: code for PTT ID, 0 to 14. Byte 14, bits 0 and 1: 0 High, 1 Low. Byte 15: 64 wide, 8 busy lock, 4 scan, 3 PTT ID
function getCh(i){const a=o(i),f=img[a+15];return{name:name7(nm(i)),rx:bcd(img,a),tx:bcd(img,a+4),perm:bcd(img,a+4)?0:1,mode:'FM',narrow:!(f&64),rxt:tin(rd16(a+8)),txt:tin(rd16(a+10)),high:(img[a+14]&3)!==1,mid:false,scan:!!(f&4),busy:!!(f&8),pid:f&3,code:img[a+12]&15}}
function setCh(i,c){const a=o(i),fresh=!hasCh(i);if(fresh){img.fill(0,a,a+16);wipe(nm(i),16)}
 wbcd(a,c.rx);if(c.perm===1||!c.tx){if(fresh||bcd(img,a+4))img.fill(255,a+4,a+8)}else wbcd(a+4,c.tx);wtone(a+8,c.rxt);wtone(a+10,c.txt);
 const hi=c.high||c.mid;if(fresh||hi!==((img[a+14]&3)!==1))img[a+14]=img[a+14]&0xfc|(hi?0:1);
 img[a+15]=img[a+15]&0xb3|(c.narrow?0:64)|(c.busy?8:0)|(c.scan?4:0);if(c.pid!==undefined)img[a+15]=img[a+15]&0xfc|c.pid&3;if(c.code!==undefined)img[a+12]=img[a+12]&0xf0|c.code&15;
 const n=caps(c.name);if(n!==name7(nm(i)))pname(nm(i),7,n)}
const delCh=i=>{wipe(o(i),16);wipe(nm(i),16)},dupCh=(i,j)=>{for(const f of[o,nm])img.copyWithin(f(j),f(i),f(i)+16)};
const swapCh=(a,b)=>{for(const f of[o,nm]){const t=img.slice(f(a),f(a)+16);img.copyWithin(f(a),f(b),f(b)+16);img.set(t,f(b))}};
/* ---------- files ---------- */
const looks=d=>{let bad=0;for(let i=0;i<NCH;i++)if(d[o(i)]!==255&&!(bcd(d,o(i))>=6500000&&bcd(d,o(i))<=52000000))bad++;return bad<=2};
const HEAD=[0xaa,0x30,0x76,4,0,5,0x20,0xdd],tag=d=>String.fromCharCode(...d.subarray(TAG,TAG+14)).replace(/[^ -~]+/g,' ').trim(),mhzAt=(d,a)=>{const h=d[a].toString(16).padStart(2,'0')+d[a+1].toString(16).padStart(2,'0');return/^\d{4}$/.test(h)?+h:0};
// The limits as they have to be. A write by a program that doesn't know this radio can shift them by a byte: such ones are never sent
const limits=d=>d[LIM]<2&&d[LIM+5]<2&&d[LIM+10]<2&&mhzAt(d,LIM+1)>=100&&mhzAt(d,LIM+3)<=300&&mhzAt(d,LIM+1)<mhzAt(d,LIM+3)&&mhzAt(d,LIM+6)>=300&&mhzAt(d,LIM+8)<=600&&mhzAt(d,LIM+6)<mhzAt(d,LIM+8);
// As its maker's program writes them: 136 to 260, 400 to 520, nothing above 480; the last five are always the same
const STD=[1,1,0x36,2,0x60,1,4,0,5,0x20,0,14,15,16,17,21];
// A plain UV-5R has the same layout. A file is taken when CHIRP's note says UV-5RX3, or when its limits go up to 1.25 m
function parse(d){if(d.length===SIZE-8){const b=new Uint8Array(SIZE);b.set(HEAD);b.set(d,8);d=b}	// a full backup has no answer in front
 const ex=chirpNotes(d,SIZE,SIZE);if(d.length<SIZE||d.length>SIZE&&!ex)return null;const s=d.slice(0,SIZE);
 return looks(s)&&(ex?.model==='UV-5RX3'||(!ex||ex.vendor==='Baofeng'&&ex.model==='UV-5R')&&/^HN5RV/.test(tag(s))&&limits(s)&&mhzAt(s,LIM+3)>=225)?{img:s,extra:ex}:null}
const build=m=>chirpFile(m,extra||{mem_extra:{},rclass:'DynamicRadioAlias',vendor:'Radioddity',model:'UV-5RX3',variant:'',chirp_version:'next-20261120'});
/* ---------- settings ---------- */
// heading, rows: name, address, choices (0: on or off), then the lowest bit and the number of bits if it isn't the whole byte. Or a kind: see ctl
const L=t=>t.map((x,i)=>[i,x]),each=(a,b,f)=>[...Array(b-a+1).keys()].map(k=>[k+a,f(k+a)]),S=n=>SET+n,LAMP=L(['Off','Blue','Orange','Purple']),SHOW=L(['Channel number','Name','Frequency']),ID=L(['Off','At the start','At the end','Both']);
const DT='0123456789ABCD*#',CODES=each(0,14,i=>'Code '+(i+1)),MS=each(0,195,i=>50+10*i+' ms');
const SETS=[['Receiving',[['Squelch',S(0),L(['0 (open)',1,2,3,4,5,6,7,8,9])],['Scan resumes',S(18),L(['After some seconds','After the signal','Never: stays on a signal'])],['Dual watch',S(7),0],['FM broadcast can be used',S(42),0,4,1]]],
 ['Transmitting',[['Time limit',S(9),each(0,39,i=>{const s=15*(i+1);return s<60?s+' s':Math.floor(s/60)+' min'+(s%60?` ${s%60} s`:'')})],['Dual watch transmits on',S(34),L(['Off','Side A','Side B'])],['Busy lock, for all channels',S(23),0],['VOX',S(4),[[0,'Off'],...each(1,10,i=>i+' of 10')]],['Roger beep',S(39),0],['Quiet tail',S(35),0],['Repeater tail',S(36),[[0,'Off'],...each(1,10,i=>i*100+' ms')]],['Repeater tail, delay',S(37),[[0,'Off'],...each(1,10,i=>i*100+' ms')]]]],
 ['Sounds',[['Startup beep',null],['Key beep',S(8),0],['Voice prompts',S(14),L(['Off','English','Chinese'])]]],
 ['Screen',[['Light goes off after',S(6),[[0,'Off'],...each(1,24,i=>i+' s')]],['Light while waiting',S(29),LAMP],['Light while receiving',S(30),LAMP],['Light while transmitting',S(31),LAMP],['Channels on side A show',S(21),SHOW],['Channels on side B show',S(22),SHOW],['Start picture',S(38),L(['All of the screen, as a test','Your text'])],['Start text, line 1',TXT,'text'],['Start text, line 2',TXT+7,'text']]],
 ['Radio',[['Battery saver',S(3),L(['Off','1:1','1:2','1:3','1:4'])],['Keys lock by themselves',S(24),0],['Keys are locked now',S(45),0],['Starts with',S(44),L(['Frequency (VFO)','Channels'])],['Alarm key',S(32),L(['Sounds here only','Sends a tone','Sends a code'])],['Alarm is heard here',S(42),0,3,1],['The radio’s menu can be used',S(42),0,0,1],['The radio’s menu has Reset',S(42),0,1,1]]],
 ['Codes with DTMF',[['Own ID',ANI+42,'code',5,10],['Own ID is sent',ANI+47,ID,0,2],['PTT ID in the VFO',S(19),ID],['PTT ID, delay',S(20),each(0,50,i=>i+' ms')],['Alarm code',ANI+10,'code',3,16],['Heard while sending',S(16),L(['Nothing','Keys','ID','Keys and ID'])],['Length of a tone',ANI+50,MS],['Pause between tones',ANI+51,MS],...CODES.map(([i,t])=>[t,PID+16*i,'code',5,16])]],
 ...VFO.map((a,k)=>{const V=`VFO ${'AB'[k]}: `;return['VFO '+'AB'[k],[[V+'frequency',a,'freq'],[V+'shift',a+20,L(['None','+','−']),4,2],[V+'offset, MHz',a+8,'offs'],[V+'receive tone',a+14,'tone'],[V+'transmit tone',a+16,'tone'],[V+'power',a+23,L(['High','Low']),7,1],
  [V+'width',a+23,L(['25 kHz, wide','12.5 kHz, narrow']),6,1],[V+'step',a+22,L([2.5,5,6.25,10,12.5,20,25,50].map(x=>x+' kHz')),4,3],[V+'PTT ID code',a+20,CODES,0,4]]]}),
 ['Band limits',[['2 m and 1.25 m',LIM+1,'vhf'],['Transmits on 2 m and 1.25 m',LIM,0,0,1],['Transmits on 70 cm',LIM+5,0,0,1],['Transmits above 480 MHz',LIM+10,0,0,1]]]];
const ROWS=SETS.flatMap(([,R])=>R).filter(r=>r[1]!==null),inLim=r=>r[1]>=LIM,inTxt=r=>r[2]==='text';
const at=r=>[r[1],r[3]||0,r[4]||8],gbit=([a,l,n],m=img)=>m[a]>>l&(1<<n)-1,pbit=([a,l,n],v)=>{const k=(1<<n)-1<<l;img[a]=img[a]&~k|v<<l&k};
const hasSet=()=>!blank(SET,40),done=()=>{touch();draw()};
const digits=(a,n)=>{let v=0;for(let k=0;k<n;k++){if(img[a+k]>9)return 0;v=v*10+img[a+k]}return v},pdig=(a,n,v)=>{for(let k=n-1;k>=0;k--){img[a+k]=v%10;v=Math.floor(v/10)}};
const no=t=>{say(t);return false};
function ctl(r){const[,a,k,x,y]=r;if(a===null)return noSound('No switch: its maker’s firmware has none');
 if(k==='text')return inp(name7(a),v=>{pname(a,7,plain(v).toUpperCase().slice(0,7).padEnd(7));done()},{maxLength:7});
 if(k==='code'){const s=[];for(let i=0;i<x&&img[a+i]<16;i++)s.push(DT[img[a+i]]);return inp(s.join(''),v=>{v=v.trim().toUpperCase();const n=[...v].map(c=>DT.indexOf(c));if(v.length>x||n.some(c=>c<0||c>=y))return no(`Up to ${x} of ${DT.slice(0,y).split('').join(' ')}`);for(let i=0;i<x;i++)img[a+i]=i<n.length?n[i]:255;done()},{maxLength:x})}
 if(k==='freq')return inp(mhz(digits(a,8)),v=>{const f=hz(v);if(!f||!can(f))return no('136 to 174, 200 to 260 or 400 to 520 MHz.');pdig(a,8,f);img[a+18]=img[a+18]&0xfe|(f>=40000000?1:0);done()},{inputMode:'decimal'});
 if(k==='offs')return inp((digits(a,6)/1000).toFixed(3),v=>{const f=Math.round(+String(v).replace(',','.')*1000);if(!(f>=0&&f<100000)||!String(v).trim())return no('0 to 99.999 MHz.');pdig(a,6,f);done()},{inputMode:'decimal'});
 if(k==='tone')return inp(tin(rd16(a)),v=>{if(tenc(v)===null||tout(v)===null)return no('A tone such as 100.0, or a DCS code such as D023N. Empty for none.');wr16(a,tout(v));done()},{placeholder:'none'});
 if(k==='vhf'){const v=mhzAt(img,a)+'-'+mhzAt(img,a+2),c=[['136-260','136 to 260 MHz, with 1.25 m'],['136-174','136 to 174 MHz, without 1.25 m']];return sl(v,c.some(q=>q[0]===v)?c:[[v,`as on the radio (${v} MHz)`],...c],s=>{img.set(s==='136-260'?[1,0x36,2,0x60]:[1,0x36,1,0x74],a);done()})}
 const w=at(r),v=gbit(w),to=n=>{pbit(w,+n);done()};if(!k)return el('input',{type:'checkbox',checked:v===1,onchange(e){to(e.target.checked?1:0)}});
 return sl(v,k.some(([q])=>q===v)?k:[[v,`as on the radio (${v})`],...k],to)}
function settings(m){if(!hasSet())return page(m,el('h2',{textContent:'Settings'}),el('p',{textContent:'This file has no radio settings in it. Read the radio first.'}));
 const lim=limits(img);page(m,...SETS.flatMap(([h,R])=>h==='Band limits'&&!lim?[el('h2',{textContent:h}),el('p',{textContent:'The band limits in this file are damaged, so they aren’t shown and won’t be written: the radio keeps what it has. If this was read from the radio just now, its own are damaged. Then put the standard ones back and write.'}),btn('Put the standard limits back',()=>{img.set(STD,LIM);done()})]:[el('h2',{textContent:h}),el('fieldset',{},...R.flatMap(r=>field(r[0],ctl(r)))),
   ...(h==='Band limits'?[el('p',{className:'note',textContent:'If 1.25 m stopped working after another program wrote to the radio, choose “with 1.25 m” here and write. The switch above 480 MHz is in its maker’s program too; the radio comes with it off.'})]:[])]),
  el('p',{className:'note',textContent:'Power, width, tones, busy lock and PTT ID belong to a channel. The buttons can’t be changed: its maker’s firmware has no setting for them. It gives programs no access to its FM broadcast stations either.'}),
  el('p',{className:'note',textContent:'Not here: the squelch steps of each band. They are calibration, not a setting, and the backup has them.'}),el('p',{className:'note',textContent:'Write radio sends the settings together with the channels.'}))}
/* ---------- cable ---------- */
const HI=[0x50,0xbb,0xff,0x20,0x12,0x07,0x25],LOST='No answer from the radio. Switch it off, push the plug all the way in, switch it on, turn the volume up and wait until it shows its frequencies. No station should be on the air on the frequency it is on.';
let PORT='',head8=null,other='',owed=false,trace='';const text=b=>String.fromCharCode(...b).replace(/[^ -~]+/g,' ').trim(),hex=b=>[...b].map(x=>x.toString(16).padStart(2,'0')).join(' ')||'nothing';
// How far it came and what the radio sent, for the messages: without that nobody can tell why a radio wasn't read
const seen=()=>trace&&`\n\nWhat the radio sent last: ${trace}`;
// The seven bytes go in one piece, 10 ms apart, as CHIRP sends them; every other try without a pause, as the maker's program does. Its first answer is
// 8 bytes that end in DD, or 12 on some, with an 01 in between. They are the first 8 of the file
async function knock(t=0){other='';head8=null;owed=false;let r=await xf(HI,1,1000,true,t&1?0:10);trace='start: '+hex(r);if(r[0]!==6)return false;
 r=await xf([2],8,1000);if(r.length===8&&r[7]!==0xdd)r=new Uint8Array([...r,...await xf([],4,400)]);trace+=', name: '+hex(r);if(r.length===12)r=new Uint8Array([r[0],r[3],r[5],...r.slice(7)]);if(r.length!==8||r[7]!==0xdd)return false;
 const q=await xf([6],1,1000);trace+=', go: '+hex(q);if(q[0]!==6)return false;head8=r;return true}
// After a block the radio gets 06 and answers with 06: some at once, some only together with the next answer. CHIRP and the maker's program never wait
// for it before they go on, so a 06 in front of an answer is taken as that
async function one(a,n){let r=await xf([0x53,a>>8,a&255,n],n+4,1500);if(r[0]===6&&r.length===n+4){const q=await xf([],1,300);r=new Uint8Array([...r.slice(1),...q])}
 if(r.length!==n+4||r[0]!==0x58||r[1]!==a>>8||r[2]!==(a&255)||r[3]!==n){trace=`block ${a.toString(16)}: ${r.length} bytes, ${hex(r.slice(0,8))}`;return null}
 owed=(await xf([6],1,owed?20:120))[0]!==6;await nap(10);return r.slice(4)}
// A block that doesn't come is asked for once more. Then the radio is left alone until it is a radio again, and called anew
async function rd(a,n=64){for(let t=0;t<7;t++){if(stop)throw new Err('');const r=await one(a,n);if(r)return r;await xf([],0,1,true);if(!t)continue;await nap(2000);if(await knock(t)&&a>=0x1ec0)await one(0x1e80,64)}
 throw new Err('The radio stopped answering. Switch it off and on, push the plug all the way in and try again.'+seen())}
// The upper block gives nonsense when it is read first, so another one goes before it
const low=()=>rd(0x1e80);
async function version(){await low();return text((await rd(0x1ec0)).slice(48,62))}
const open=p=>api('/open?baud=9600&port='+encodeURIComponent(p)),bye=async()=>{try{await api('/close')}catch(e){}};
async function mine(){const v=await version();if(!/^HN5RV/.test(v))other=v||'?';return!other}
async function hello(p){PORT=p;went=[];await open(p);for(let t=0;t<8;t++){if(stop)throw new Err('');if(await knock(t)){if(await mine())return;throw new Err(`This radio answers like a UV-5R, but its firmware calls itself “${other}”, and not HN5RV as the UV-5RX3 does. Its memory may be laid out in another way, so it is left alone. Nothing was changed.`)}await nap(t%3===2?2500:700)}throw new Err(LOST+seen())}
async function who(p){await open(p);for(let t=0;t<2;t++){if(stop)throw new Err('');if(await knock(t)){const m=await mine();await bye();return m?{fw:''}:null}await nap(500)}return null}
// Newer ones lose the byte at 0x1fcf when 64 bytes are read there, and everything behind it moves: then the last 64 are read in steps of 16
async function part(a){if(a<0x1fc0)return rd(a);const d=await rd(a);if(d[15]!==255)return d;const r=new Uint8Array(64);for(let k=0;k<64;k+=16)r.set(await rd(a+k,16),k);return r}
const BLOCKS=[...Array(0x60).keys()].map(k=>k*64).concat([0,1,2,3,4].map(k=>0x1ec0+k*64));
async function readAll(name,f0,f1){const d=new Uint8Array(SIZE);for(let k=0;k<BLOCKS.length;k++){if(stop)throw new Err('');if(!(k&3))step(name,f0+(f1-f0)*k/BLOCKS.length);if(BLOCKS[k]===0x1ec0)await low();d.set(await part(BLOCKS[k]),8+64*k)}d.set(head8);
 if(!looks(d))throw new Err('What the radio sent doesn’t look like a UV-5RX3’s memory, so it is left alone.');return d}
const diff=(a,b)=>{const r=[];for(let k=8;k<SIZE;k+=16)if(a.subarray(k,k+16).some((x,i)=>x!==b[k+i]))r.push(k);return r};
/* Writing. Newer ones store what they are sent only when the session ends, and only when all of it came: up to 2.89 just the blocks that differ were sent and read again at once, and a real
   radio confirmed them all and kept none. A part of the upper block even wipes its neighbours (CHIRP's issue 10505). So it goes as CHIRP and uv5rtool do it: the radio is left alone after the
   read until it has started again, then the whole main block goes out in order, in a session of its own, and nothing is read before the radio has started again after that.
   The upper block, which has the calibration, goes with it only when something in it changes, or on the second try, and then always as a whole, with what was read from this radio */
const range16=(a,b)=>[...Array((b-a)/16).keys()].map(k=>a+16*k),MAIN=range16(8,UP).filter(a=>a!==0xcf8&&a!==0xdf8),UPPER=range16(UP,SIZE);let went=[];
async function anew(f,text,n){try{await api('/close')}catch(e){}for(let k=n;k>0;k--){if(stop)throw new Err('');step(`${text} Waiting ${k} s…`,f);await nap(1000)}
 await open(PORT);const t0=Date.now();for(let t=0;t<6;t++){if(stop)throw new Err('');step('Asking the radio again…',f);if(await knock(t)){went.push(`answered after ${n+Math.round((Date.now()-t0)/1000)} s`);return true}await nap(3000)}return false}
async function put(d,upper,f0,f1){if(upper&&!/^HN5RV/.test(tag(d)))throw new Err('The block with calibration and band limits wasn’t read properly, so nothing was written. Switch the radio off and on and choose Write radio again.');
 const B=upper?[...MAIN,...UPPER]:MAIN,part=(f1-f0)/10,first='The radio starts again before it is written.';
 for(let t=0;;t++){if(!await anew(f0,first,6))throw new Err('The radio didn’t answer again after it was read. Nothing was changed. Switch it off and on and choose Write radio again.'+seen());
  let k=0;for(;k<B.length;k++){const a=there(B[k]);if(!(k&7))step('Writing… Don’t touch the cable.',f0+part+(f1-f0-2*part)*k/B.length);
   const[r]=await Promise.all([xf([0x58,a>>8,a&255,16,...d.slice(B[k],B[k]+16)],1,1500),nap(50)]);if(r[0]!==6){trace=`block ${a.toString(16)}: ${hex(r)}`;break}}
  went.push(`${k} of ${B.length} blocks confirmed`);if(k===B.length)break;if(!k&&t<2)continue;
  throw new Err(k?`The radio stopped confirming after ${k} of ${B.length} blocks, so its memory may be incomplete now. Switch it off and on and choose Write radio again. Backups… at the top has the copy from just before.${seen()}`:'The radio didn’t take the first block. Nothing was changed. Switch it off and on and choose Write radio again.'+seen())}
 if(!await anew(f1-part,'Everything is sent. The radio stores it and starts again.',8))throw new Err('Everything was sent, but the radio didn’t answer afterwards, so it couldn’t be checked. Switch it off and on, then choose Write radio once more: if all is well, it says that there is nothing to write.'+seen())}
/* The check after a write covers what the pages set, and nothing else. The settings are numbered like the radio's menu, and the menus in between, which belong to the channel or VFO in use
   (1 step, 2 power, 5 width, 10 to 13 tones, 25 shift, 33 band and others), are filled in by the radio itself. So are the VFOs, the mode in use and the key lock when it starts again */
const OWN=a=>a>=SET+43&&a<SET+48||a>=VFO[0]&&a<VFO[1]+0x20,HEX=(d,a,n)=>[...d.subarray(a,a+n)].map(x=>x.toString(16).padStart(2,'0')).join(' ');
function differs(want,now){const L=[],up=[...Array(SIZE-UP).keys()].filter(k=>want[UP+k]!==now[UP+k]).length,bits=(a,n,m)=>{for(let k=0;k<n;k++)if((want[a+k]^now[a+k])&(m?m[k]:255))return true;return false},add=(t,a,n)=>L.push(`${t}: sent ${HEX(want,a,n)}, came back ${HEX(now,a,n)}`);
 const M=[255,255,255,255,255,255,255,255,255,255,255,255,15,0,3,79];
 for(let i=0;i<NCH;i++){const a=o(i),e=want[a]===255;if(e?now[a]!==255:bits(a,16,M))add(`Channel ${i+1}`,a,16);if(!e&&name7(nm(i),want)!==name7(nm(i),now))L.push(`Name of channel ${i+1}: sent “${name7(nm(i),want)}”, came back “${name7(nm(i),now)}”`)}
 for(const r of ROWS){const[t,a,k,x]=r,n={text:7,code:x,freq:8,offs:6,tone:2,vhf:4}[k];if(OWN(a))continue;if(n){if(bits(a,n))add(t,a,n)}else{const w=at(r),v=gbit(w,want),q=gbit(w,now),f=v=>k?k.find(([c])=>c===v)?.[1]??v:v?'on':'off';if(v!==q)L.push(`${t}: sent ${f(v)}, came back ${f(q)}`)}}
 if(up)L.push(`The block with calibration, start text and band limits: ${up} bytes differ`);return L}
function plan(old){const want=old.slice(),range=(a,n)=>want.set(img.subarray(a,a+n),a);range(8,16*NCH);range(nm(0),16*NCH);
 for(let i=0;i<NCH;i++){const a=o(i);if(want[a]!==255&&[0,1,2,3].every(k=>want[a+k]===old[a+k])){want[a+12]=want[a+12]&15|old[a+12]&0xf0;want[a+13]=old[a+13]}}	// marks of the radio itself
 if(hasSet()){const lim=limits(img),txt=!blank(UP,64);if(lim){range(LIM,11);if(STD.every((x,i)=>i<11||x===img[LIM+i]))range(LIM+11,5)}for(const r of ROWS){if(inLim(r)&&!lim||inTxt(r)&&!txt)continue;const[,a,k,x]=r,n={text:7,code:x,freq:8,offs:6,tone:2,vhf:4}[k];if(n){range(a,n);if(k==='freq')want[a+18]=want[a+18]&0xfe|img[a+18]&1}else{const[b,l,q]=at(r),m=(1<<q)-1<<l;want[b]=want[b]&~m|img[b]&m}}}
 let cur=old,round=0;if(!diff(want,old).length)return[];return[{name:'Channels and settings',size:MAIN.length*16,write:(a,b)=>put(want,round++>0||diff(want,cur).some(k=>k>=UP),a,b),good:now=>{cur=now;return!differs(want,now).length},
  tell:now=>[`How it went: ${went.join(', ')}.`,...differs(want,now)]}]}
addRadio({id:'uv5rx3',name:'Baofeng UV-5RX3',short:'UV-5RX3',nch:NCH,nameLen:7,noMid:true,ext:'.img',accept:'.img,.bin',setWord:'',modes:[['FM','FM']],tabs:{Settings:settings},
 startText:'For the UV-5R with 2 m, 1.25 m and 70 cm that Radioddity sells, with the firmware it came with. Opens the .img files CHIRP saves for it. Files saved here open in CHIRP too.',
 startNote:'Switch the radio on normally and plug in the cable. No keys to hold.',fileHint:'A UV-5RX3 .img file starts at 6,472 bytes. Files of a UV-5R with 2 m and 70 cm only aren’t opened here.',
 how:'Switch the radio on normally and push the plug all the way in. No keys to hold. Choose a frequency on which nobody is talking.',after:'If the radio doesn’t start again by itself, switch it off and on.',
 blank(){return new Uint8Array(SIZE).fill(255)},parse,build,summary:()=>`${all(NCH,hasCh).length} channels.`,
 hasCh,getCh,setCh,delCh,swapCh,dupCh,sets:()=>[],names:()=>['',''],byName(){},dmrRows:()=>[],
 side(c,up){return[el('fieldset',{},...field('Busy lock',el('input',{type:'checkbox',checked:!!c.busy,onchange(e){c.busy=e.target.checked;up()}})),...field('PTT ID',sl(c.pid||0,ID,v=>{c.pid=+v;up()})),...(c.pid?field('PTT ID code',sl(c.code||0,CODES,v=>{c.code=+v;up()})):[]))]},
 notes(c){const n=[],t=c.perm===1?0:c.tx;if(tout(c.rxt)===null||tout(c.txt)===null)n.push('This radio doesn’t have that DCS code.');if(!can(c.rx)||t&&!can(t))n.push('The radio covers 136 to 174, 200 to 260 and 400 to 520 MHz.');
  if(t&&limits(img)){if(t<=26000000&&t>mhzAt(img,LIM+3)*1e5)n.push('The band limits on the Settings page end below this: the radio won’t transmit here.');if(t>48000000&&!(img[LIM+10]&1))n.push('Transmitting above 480 MHz is off on the Settings page.');if(!(img[t<30000000?LIM:LIM+5]&1))n.push('Transmitting on this band is off on the Settings page.')}
  if(t>46755000&&t<46772500&&t%2500===1250)n.push('GMRS 8 to 14 allows half a watt and narrow only. The maker’s firmware doesn’t see to that, and Low is more: 0.73 W on the one radio that was measured.');return n},
 fit(c){if(c.mode!=='FM')return c.mode+', which this radio can’t do';if(!can(c.rx)||c.perm!==1&&c.tx&&!can(c.tx))return'outside this radio’s range';if(tout(c.rxt)===null||tout(c.txt)===null)return'a tone this radio doesn’t have';return{...c,name:caps(c.name),high:c.high||c.mid,mid:false}},
 picker:()=>({el:null,say:'Names have 7 letters, in capitals. The radio has High and Low only: Medium becomes High.',done(){}}),
 problems:()=>[],askWrite:async()=>'all',who,hello,bye,readAll,plan,
 memory:{size:0x1940,unit:64,read:async i=>{if(BLOCKS[i]===0x1ec0)await low();return part(BLOCKS[i])},why:'Do this once, before you change anything.',say:'This reads channels, settings, DTMF codes, band limits and squelch steps. The firmware isn’t in it: the radio doesn’t give it away.'},
 noFw:'There is no KITSUNE firmware for this radio, and none can be installed: the processor in the UV-5R family can be programmed only once, in the factory. No update mode is known for the UV-5RX3, and its maker’s program only reads and writes channels and settings. It keeps the firmware it came with. What can be changed is on the Settings page.',
 help:[['Changing channels on a UV-5RX3','Switch the radio on normally, then Read radio, edit, Write radio. A write takes about a minute: the whole memory is sent, and the radio starts again before and after it. That is normal. Leave the cable in until the program says that it is done.','The program asks the radio for its firmware first and leaves one alone that isn’t HN5RV. A UV-5R without 1.25 m can have that firmware too: its memory is laid out alike, but it can’t use the 1.25 m channels.','It has two powers. By its manual High is 5 W on 2 m and 4 W on 1.25 m and 70 cm, and Low is 1 W. One radio was measured: 3.9 and 0.72 W on 2 m, 5.08 and 0.73 W on 70 cm, and 5.5 W on 1.25 m, on Low as well as on High. So don’t count on Low there.','Its buttons are fixed: CALL is FM broadcast, held the alarm. MONI is the lamp, held the monitor.','If the radio was unlocked by holding keys while switching it on, writing from here leaves that alone: only what the pages show is sent. A reset on the radio may undo it.','The radio keeps its maker’s firmware, so the buttons and menus of MIKA and KITSUNE are not on it.'],
  ['1.25 m doesn’t transmit','CHIRP’s users found that writing to this radio with it can damage the block with the band limits. After that 222 to 225 MHz no longer transmits, while 2 m and 70 cm still do. On the Settings page, under Band limits, choose “with 1.25 m”, or put the standard limits back if it says that they are damaged, and write.','This program sends that block only when you change the start text or the limits, and then as a whole, as this radio needs it.'],
  ['Files','.img files are CHIRP’s: open them here, and open files saved here in CHIRP as Radioddity UV-5RX3. The full backup from the Firmware page opens here as well.']],
});
})();
