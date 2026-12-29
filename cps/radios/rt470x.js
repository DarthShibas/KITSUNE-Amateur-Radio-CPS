// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The KITSUNE Project
// Radtel RT-470X, with the firmware of its maker: 256 channels of 32 bytes, the two VFOs, settings, DTMF codes, and the IDs of other radios with their names. The file is the
// radio's memory as CHIRP's .img files have it. Layout and cable commands as published for this radio. There is no MIKA firmware for it so far.
(()=>{
'use strict';
const NCH=256,BL=64,SIZE=0xb300,SET=0x9000,DTM=0xa000,PID=0xa020,ANI=0xb000,ANN=0xb0c0,o=i=>32*i;
const D=[...DCS,0o645].sort((a,b)=>a-b);
const bcd=(d,a)=>{let v=0;for(let k=3;k>=0;k--){const x=d[a+k];if((x&15)>9||x>>4>9)return 0;v=v*100+(x>>4)*10+(x&15)}return v},wbcd=(a,v)=>{for(let k=0;k<4;k++){const x=v%100;img[a+k]=Math.floor(x/10)<<4|x%10;v=Math.floor(v/100)}};
const can=f=>f>=1800000&&f<=100000000,air=f=>f>=11800000&&f<13700000,sends=f=>f>=13600000&&f<=17400000||f>=22000000&&f<=26000000||f>=40000000&&f<=52000000;
const tin=v=>v===0||v===65535?'':v>=600?(v/10).toFixed(1):v<=D.length?tdec(0x2000|D[v-1]):v<=2*D.length?tdec(0x3000|D[v-D.length-1]):'';
const tout=s=>{const v=tenc(s||'');if(!v)return 0;const k=v>>12,x=v&4095;if(k===1)return x;const n=D.indexOf(x);return n<0?null:n+1+(k===3?D.length:0)};
const wtone=(a,t)=>{if(tin(rd16(a))!==(t||''))wr16(a,tout(t)||0)};
const hasCh=i=>img[o(i)]!==255&&bcd(img,o(i))>0;
// Byte 12: code for the DTMF ID, 0 to 14. Byte 13, bits 0 and 1: when it is sent. Byte 14, bits 0 and 1: 0 High, 1 Low, 2 Medium, not in the order of the RT-900 BT;
// above them the scrambler. Byte 15: 64 narrow, 48 voice privacy, 8 busy lock, 4 scan. AM isn't stored: the radio uses it in the air band by itself
function getCh(i){const a=o(i),rx=bcd(img,a),tx=bcd(img,a+4),p=img[a+14]&3,f=img[a+15];
 return{name:gname(a+20,12),rx,tx,perm:tx?0:1,mode:air(rx)?'AM':'FM',narrow:!!(f&64),rxt:tin(rd16(a+8)),txt:tin(rd16(a+10)),high:p===0||p===3,mid:p===2,scan:!!(f&4),busy:!!(f&8),pid:img[a+13]&3,code:img[a+12]&15,coded:!!(f&48||img[a+14]>>2)}}
function setCh(i,c){const a=o(i),fresh=!hasCh(i),was=fresh?-1:bcd(img,a+4);if(fresh){img.fill(0,a,a+16);img.fill(255,a+16,a+32)}
 wbcd(a,c.rx);if(c.perm===1||!c.tx){if(was)img.fill(255,a+4,a+8)}else if(c.tx!==was)air(c.rx)?img.fill(255,a+4,a+8):wbcd(a+4,c.tx);	// nothing new in the air band transmits
 wtone(a+8,c.rxt);wtone(a+10,c.txt);const p=c.high?0:c.mid?2:1;if(!(c.high&&(img[a+14]&3)===3))img[a+14]=img[a+14]&0xfc|p;
 img[a+15]=img[a+15]&0xb3|(c.narrow?64:0)|(c.busy?8:0)|(c.scan?4:0);if(c.pid!==undefined)img[a+13]=img[a+13]&0xfc|c.pid&3;if(c.code!==undefined)img[a+12]=img[a+12]&0xf0|c.code&15;
 if(c.name!==gname(a+20,12))pname(a+20,12,c.name||'')}
const delCh=i=>wipe(o(i),32),dupCh=(i,j)=>{img.copyWithin(o(j),o(i),o(i)+32)};
const swapCh=(a,b)=>{const t=img.slice(o(a),o(a)+32);img.copyWithin(o(a),o(b),o(b)+32);img.set(t,o(b))};
/* ---------- files ---------- */
const looks=d=>{let bad=0;for(let i=0;i<NCH;i++)if(d[o(i)]!==255&&!can(bcd(d,o(i))))bad++;return bad<=2};
// CHIRP's .img or a full backup made here. The RT-470, RT-470L and RT-470X plus have files of the same shape, so CHIRP's note has to name this one
let board='';
function parse(d){const ex=chirpNotes(d,SIZE,SIZE);if(d.length!==SIZE&&!ex)return null;if(ex&&ex.model!=='RT-470X')return null;const s=d.slice(0,SIZE);if(!looks(s))return null;board='';return{img:s,extra:ex}}
const build=m=>chirpFile(m,extra||{mem_extra:{},rclass:'RT470XRadio',vendor:'Radtel',model:'RT-470X',variant:'',chirp_version:'next-20261120'});
/* ---------- settings ---------- */
// heading, rows: name, byte behind 0x9000, choices (0: on or off), then the lowest bit and the number of bits if it isn't the whole byte
const L=t=>t.map((x,i)=>[i,x]),each=(a,b,f)=>[...Array(b-a+1).keys()].map(k=>[k+a,f(k+a)]),SHOW=L(['Name','Frequency','Channel number']),MODE=L(['Frequency','Channel']),ID=L(['Never','At the start','At the end','Both']),CODES=each(0,14,i=>'Code '+(i+1));
const SETS=[['Receiving',[['Squelch',0,[[0,'0 (open)'],...each(1,9,i=>i)]],['Scan resumes',10,[[1,'After the signal'],[0,'After some seconds'],[2,'Never: stays on a signal']]],['Dual watch',4,0],['Side A shows',26,MODE,0,1],['Side B shows',26,MODE,4,1],['FM broadcast switched off',25,0]]],
 ['Transmitting',[['Time limit',5,L(['Off','30 s','1 min','2 min','4 min','8 min'])],['PTT transmits on',0x13,[[0,'The selected side'],[1,'Always A'],[2,'Always B']]],['VOX',2,[[0,'Off'],...each(1,9,i=>i+' of 9')]],['VOX ends after',32,each(0,15,i=>(i+5)*100+' ms')],['Quiet tail',20,0],['Tail tone',0x22,L(['55 Hz','62.5 Hz'])],['Roger beep',23,L(['Off','Beep','1200 Hz tone'])],['MDC-1200 tone after receiving',0x2f,L(['Off','On']),0,2],['Repeater tail',21,[[0,'Off'],...each(1,10,i=>i*100+' ms')]],['Repeater tail, delay',22,[[0,'Off'],...each(1,10,i=>i*100+' ms')]],['Repeater tone burst',0x1e,L(['1000 Hz','1450 Hz','1750 Hz','2100 Hz'])]]],
 ['Sounds',[['Startup beep',null],['Key beep',6,0],['Voice prompts',7,0],['Language',8,L(['English','Chinese'])]]],
 ['Screen',[['Light goes off after',3,L(['Always on','5 s','10 s','15 s','20 s','30 s','1 min','2 min','3 min'])],['Channels on side A show',13,SHOW],['Channels on side B show',14,SHOW],['Menu closes after',33,[...each(0,9,i=>(i+1)*5+' s'),[10,'1 min']]],['Start picture',28,L(['Logo','Battery voltage'])]]],
 ['Radio',[['Keys lock by themselves',16,L(['Off','After 5 s','After 10 s','After 15 s'])],['Keys are locked now',27,0],['Battery saver',1,L(['Off','Normal','Super','Deep'])],['Alarm',17,L(['Sounds here only','Sends a tone','Sends a code'])],['Alarm is heard here',18,0],['A tone that was found is saved for',41,L(['Both','Receiving','Transmitting'])]]]];
const CALL=[['Own ID',0x2a,each(0,59,i=>'ID '+(i+1))],['DTMF ID is sent',11,ID],['DTMF ID, delay',12,L(['None','100 ms','200 ms','400 ms','600 ms','800 ms','1000 ms'])],['DTMF heard while sending',9,L(['Off','Keys','ID','Keys and ID'])],['Length of a tone',0x1007,L(['50 ms','100 ms','200 ms','300 ms','500 ms'])],['Pause between tones',0x1008,L(['50 ms','100 ms','200 ms','300 ms','500 ms'])]];
const KEYS=[[255,'Nothing'],[7,'FM broadcast'],[10,'Power'],[28,'Scan'],[29,'Search for a frequency'],[8,'Flashlight'],[12,'Weather'],[5,'Monitor']],BTNS=[['Top key',0x2e,'Fixed'],['Side key 1 (PF2)',0x2b,0x2c],['Side key 2 (PF3)',0x2d,0x30]];
const at=r=>[SET+r[1],r[3]||0,r[4]||8],gbit=([a,l,n],m=img)=>m[a]>>l&(1<<n)-1,pbit=([a,l,n],v)=>{const k=(1<<n)-1<<l;img[a]=img[a]&~k|v<<l&k};
const hasSet=()=>!blank(SET,BL),none=(m,h)=>page(m,el('h2',{textContent:h}),el('p',{textContent:'This file has no radio settings in it. Read the radio first.'})),done=()=>{touch();draw()};
const pickOf=(v,c,to)=>sl(v,c.some(([k])=>k===v)?c:[[v,`as on the radio (${v})`],...c],to);
function ctl(r){if(r[1]===null)return noSound('No switch: none is known in its maker’s firmware');const w=at(r),v=gbit(w),to=x=>{pbit(w,+x);done()};
 return r[2]?pickOf(v,r[2],to):el('input',{type:'checkbox',checked:v===1,onchange(e){to(e.target.checked?1:0)}})}
function settings(m){if(!hasSet())return none(m,'Settings');
 page(m,...SETS.flatMap(([h,R])=>[el('h2',{textContent:h}),el('fieldset',{},...R.flatMap(r=>field(r[0],ctl(r))))]),
  el('p',{className:'note',textContent:'Power, width, tones and busy lock belong to a channel. The IDs and codes are on the page DTMF. The FM stations and the two frequencies of the VFO can’t be changed here: how the radio keeps them isn’t known well enough.'}),
  el('p',{className:'note',textContent:'Write radio sends the settings together with the channels.'}))}
function buttons(m){if(!hasSet())return none(m,'Buttons');
 page(m,el('h2',{textContent:'Buttons'}),keygrid(BTNS,b=>pickOf(img[SET+b],b===0x2b?[...KEYS,[1,'PTT on side B']]:KEYS,v=>{img[SET+b]=+v;done()})),
  el('p',{className:'note',textContent:'The radio keeps its maker’s firmware, so only these keys can be changed, and only to what is in these lists. As on MIKA and KITSUNE radios: Power on side key 1, Weather on side key 2 and Monitor when it is held. There is no spectrum in its lists.'}))}
// DTMF codes: 10 is a space in CHIRP's list, 11 the star, 12 the hash, 13 to 16 are A to D
const DT='0123456789 *#ABCD',code=(a,n)=>{let s='';for(let i=0;i<n&&img[a+i]<DT.length;i++)s+=DT[img[a+i]];return s};
const cin=(a,n)=>inp(code(a,n),v=>{v=v.trim().toUpperCase();const x=[...v].map(c=>DT.indexOf(c));if(v.length>n||x.some(k=>k<0||k===10)){say(`Up to ${n} of 0 to 9, A to D, * and #`);return false}for(let i=0;i<n;i++)img[a+i]=i<x.length?x[i]:255;done()},{maxLength:n});
function dtmf(m){if(!hasSet()||blank(DTM,BL)||blank(ANI,BL))return none(m,'DTMF');
 page(m,el('h2',{textContent:'DTMF'}),el('fieldset',{},...CALL.flatMap(r=>field(r[0],ctl(r)))),el('h2',{textContent:'Codes'}),el('fieldset',{},...CODES.flatMap(([i,t])=>field(t,cin(PID+16*i,5)))),el('p',{className:'note',textContent:'A channel says whether a code is sent with PTT, and which one.'}),
  el('h2',{textContent:'IDs'}),el('p',{className:'note',textContent:'The radio knows 60 IDs of three digits, and can show a name for the last 30.'}),el('fieldset',{},...each(0,59,i=>i).flatMap(([i])=>[...field('ID '+(i+1),cin(ANI+3*i,3)),...(i<30?[]:field(`Name of ID ${i+1}`,inp(gname(ANN+16*(i-30),10),v=>{pname(ANN+16*(i-30),10,plain(v),0);done()},{maxLength:10})))])))}
/* ---------- cable ---------- */
const chars=s=>[...s].map(c=>c.charCodeAt(0)),HI=chars('PROGRAMJC81U'),hex=b=>[...b].map(x=>x.toString(16).padStart(2,'0')).join('');
const LOST='No answer from the radio. Switch it off, push the plug all the way in, switch it on and wait until it shows its frequencies.';
// Asked with F, it answers with 8 bytes that differ from one firmware to the next. Known ones of the RT-470X, with the old and the new circuit board, and of the 10 W RT-470
const OLD=['000000200020cc04'],NEW=['0000002c0020d804','000000360020dc04'],TEN=['000000260020d804','000000420020f004','0000004a0020f804','0000003a0020e804','000000420020ec04'];
let odd='',other=false;
async function knock(){other=false;odd='';const r=await xf(HI,1,900,true);if(r[0]!==6)return false;await nap(60);const f=await xf([0x46],8,1000,true),h=hex(f);if(f.length<8)return false;
 board=OLD.includes(h)?'the old circuit board':NEW.includes(h)?'the new circuit board':'';if(board)return true;
 if(TEN.includes(h)){other=true;throw new Err('This radio answers like an RT-470, the 10 W model, and not like an RT-470X, so it is left alone. Nothing was changed.')}
 if(!/^000000..0020....$/.test(h)){other=true;throw new Err(`This radio answers in another way than an RT-470X. Its memory may be laid out differently, so it is left alone. Nothing was changed.\n\nIts answer: ${h}`)}
 odd=h;board=`a firmware this program doesn’t know (${h})`;return true}
const open=p=>api('/open?baud=57600&port='+encodeURIComponent(p));
async function hello(p){await open(p);for(let t=0;t<8;t++){if(stop)throw new Err('');if(await knock())return;await nap(400)}throw new Err(LOST)}
// E ends the programming mode
const bye=async()=>{try{await xf([0x45],0,1)}catch(e){}try{await api('/close')}catch(e){}};
// A firmware nobody has seen is named on this radio's own page only
async function who(p){await open(p);for(let t=0;t<3;t++){if(stop)throw new Err('');let k=false;try{k=await knock()}catch(e){if(!other)throw e;await bye();return null}
  if(k){await bye();if(!odd)return{fw:''};if(R.id!=='rt470x')return null;throw new Err(`This looks like an RT-470X, but its answer isn’t a known one: ${odd}. The program can read this radio, but won’t write to it before that is cleared up. Menu 56 shows its version. Nothing was changed.`)}await nap(300)}return null}
const again=async n=>{for(let t=0;t<n;t++){if(stop)throw new Err('');if(await knock())return true;await nap(600)}return false};
async function rd(a){const h=[0x52,a>>8,a&255,BL];for(let t=0;t<4;t++){const r=await xf(h,BL+4,1200,true);if(r.length===BL+4&&h.every((x,i)=>x===r[i]))return r.slice(4);await nap(500);await again(3)}
 throw new Err('The radio stopped answering. Switch it off and on, push the plug all the way in and try again.')}
async function readAll(name,f0,f1){const d=new Uint8Array(SIZE);for(let a=0;a<SIZE;a+=BL){if(stop)throw new Err('');if(!(a&0x1ff))step(name,f0+(f1-f0)*a/SIZE);d.set(await rd(a),a)}
 if(!looks(d))throw new Err('What the radio sent doesn’t look like an RT-470X’s memory, so it is left alone.');return d}
// The blocks CHIRP sends, all of them and in order. What lies between them isn't known and is never written
const OUT=[[0,o(NCH)],[0x8000,0x8040],[SET,SET+BL],[DTM,0xa140],[ANI,SIZE]].flatMap(([a,b])=>[...Array((b-a)/BL).keys()].map(k=>a+k*BL));
async function put(d,f0,f1){if(odd)throw new Err(`This radio has a firmware this program doesn’t know yet, so nothing was written. Its answer: ${odd}. Menu 56 shows its version.`);
 for(let k=0;k<OUT.length;k++){const a=OUT[k];if(!(k&7))step('Writing… Don’t touch the cable.',f0+(f1-f0)*k/OUT.length);const r=await xf([0x57,a>>8,a&255,BL,...d.slice(a,a+BL)],1,4000,true);
  if(r[0]!==6)throw new Err(k?'The radio didn’t confirm a block, so its memory may be incomplete now. Switch it off and on and choose Write radio again. Backups… at the top has the copy from just before.':'The radio didn’t take the first block. Switch it off and on and choose Write radio again.')}
 // What is checked afterwards is what the radio has after it left the programming mode
 step('The radio takes it over…',f1);await xf([0x45],0,1);await nap(2500);if(!await again(15))throw new Err('Everything was sent, but the radio didn’t answer afterwards, so it couldn’t be checked. Switch it off and on, then choose Write radio once more: if all is well, it says that there is nothing to write.')}
// Channels, settings, buttons, codes and IDs come from the file; the VFOs, and what isn't known, stay as they are on the radio
const KNOWN=[...SETS.flatMap(([,R])=>R).filter(r=>r[1]!==null),...CALL.slice(0,4)].map(at).concat(BTNS.flatMap(b=>b.slice(1)).filter(b=>typeof b==='number').map(b=>[SET+b,0,8])),SPEED=CALL.slice(4).map(at);
const PARTS=[...CODES.map(([i])=>[PID+16*i,5]),[ANI,180],...each(0,29,i=>i).map(([i])=>[ANN+16*i,10])];
function plan(old){const want=old.slice();want.set(img.subarray(0,o(NCH)));let K=[],Q=[];
 if(hasSet())K=[...KNOWN];if(!blank(DTM,BL)&&!blank(ANI,BL)){K.push(...SPEED);Q=PARTS}
 for(const[a,l,n]of K){const k=(1<<n)-1<<l;want[a]=want[a]&~k|img[a]&k}for(const[a,n]of Q)want.set(img.subarray(a,a+n),a);
 const same=(b,x,n)=>{for(let i=x;i<x+n;i++)if(want[i]!==b[i])return false;return true},eq=b=>same(b,0,o(NCH))&&K.every(w=>gbit(w,want)===gbit(w,b))&&Q.every(([a,n])=>same(b,a,n));
 return eq(old)?[]:[{name:'Channels and settings',size:OUT.length*BL,write:(a,b)=>put(want,a,b),good:eq,tell:b=>{const T=[];for(let i=0;i<NCH;i++)if(!same(b,o(i),32))T.push(`Channel ${i+1}: sent ${hex(want.subarray(o(i),o(i)+32))}, came back ${hex(b.subarray(o(i),o(i)+32))}`);
  for(const w of K)if(gbit(w,want)!==gbit(w,b))T.push(`Setting at ${w[0].toString(16)}: sent ${gbit(w,want)}, came back ${gbit(w,b)}`);for(const[a,n]of Q)if(!same(b,a,n))T.push(`Codes at ${a.toString(16)}: came back different`);return T.slice(0,40)}}]}
addRadio({id:'rt470x',name:'Radtel RT-470X',short:'RT-470X',nch:NCH,nameLen:12,ext:'.img',accept:'.img,.bin',setWord:'',modes:[['FM','FM'],['AM','AM']],tabs:{Settings:settings,Buttons:buttons,DTMF:dtmf},
 startText:'For the 5 W model and its maker’s firmware, with the old or the new circuit board. Opens the .img files CHIRP saves for it. Files saved here open in CHIRP too.',
 startNote:'Switch the radio on normally and plug in the cable. No keys to hold.',fileHint:'An RT-470X .img file starts at 45,824 bytes. Files of the RT-470, RT-470L and RT-470X plus, and those of Radtel’s own program, aren’t opened.',
 how:'Switch the radio on normally, set the volume low and push the plug all the way in. No keys to hold.',after:'If the radio doesn’t start again by itself, switch it off and on.',
 blank(){board='';return new Uint8Array(SIZE).fill(255)},parse,build,summary:()=>`${all(NCH,hasCh).length} channels.${board?` The radio has ${board}.`:''}`,
 hasCh,getCh,setCh,delCh,swapCh,dupCh,sets:()=>[],names:()=>['',''],byName(){},dmrRows:()=>[],
 side(c,up){return[el('fieldset',{},...field('Busy lock',el('input',{type:'checkbox',checked:!!c.busy,onchange(e){c.busy=e.target.checked;up()}})),...field('DTMF ID',sl(c.pid||0,ID,v=>{c.pid=+v;up()})),...(c.pid?field('DTMF ID code',sl(c.code||0,CODES,v=>{c.code=+v;up()})):[]))]},
 notes(c){const n=[],t=c.perm===1?0:c.tx;if(tout(c.rxt)===null||tout(c.txt)===null)n.push('This radio doesn’t have that DCS code.');if(!can(c.rx))n.push('Outside what this radio can receive.');
  if(air(c.rx)&&c.mode!=='AM')n.push('The radio receives 118 to 137 MHz as AM by itself.');if(!air(c.rx)&&c.mode==='AM')n.push('The radio has AM in the air band only, 118 to 137 MHz: here it is FM.');if(air(c.rx)&&t)n.push('This air band channel still has a transmit frequency: set Allow to Receive only.');
  if(!air(c.rx)&&!sends(c.rx))n.push('Whether the radio works here depends on its firmware: the one with the full band receives more.');
  if(t&&!air(c.rx)&&!sends(t))n.push('Its maker names 2 m, 1.25 m and 70 cm for transmitting. Whether it transmits here isn’t known.');if(c.coded&&t)n.push('Voice scrambling is on for this channel, set on the radio (menus 8 and 53). It isn’t allowed on the ham bands and GMRS.');
  if(t>46755000&&t<46772500&&t%2500===1250)n.push('GMRS 8 to 14 allows half a watt and narrow only. The maker’s firmware doesn’t see to that, and Low is about 2 W.');return n},
 fit(c){if(!['FM','AM'].includes(c.mode))return c.mode+', which this radio can’t do';if(!can(c.rx))return'outside this radio’s range';if(c.mode==='AM'&&!air(c.rx))return'AM, which this radio has in the air band only';if(tout(c.rxt)===null||tout(c.txt)===null)return'a tone this radio doesn’t have';return{...c,name:plain(c.name).slice(0,12).trimEnd()}},
 picker:()=>({el:null,say:'Names are cut to 12 characters.',done(){}}),
 problems:()=>[],askWrite:async()=>'all',who,hello,bye,readAll,plan,
 memory:{size:SIZE,unit:BL,read:i=>rd(i*BL),why:'Do this once, before you change anything.',say:'This reads channels, settings, DTMF codes and everything else the radio gives to a computer. Its calibration may not be in it: where it is kept isn’t known. The firmware isn’t in it either.'},
 noFw:'There is no MIKA firmware for this radio so far. It keeps its maker’s firmware. Radtel has different files for the old and the new circuit board: with the wrong one the radio may never start again. The old one has version 1.x, the new one 2.x; menu 56 shows it.',
 help:[['Changing channels on an RT-470X','Switch the radio on normally, then Read radio, edit, Write radio. Don’t touch the cable until it is finished.','After reading, the line at the top says whether the radio has the old or the new circuit board. Channels and settings are the same on both.','This is for the 5 W model. The RT-470 with 10 W is left alone. An RT-470L can give the same answer as an RT-470X, so the program can’t always tell the two apart.','If the radio has a firmware this program hasn’t seen, it can be read but not written.','By CHIRP’s list it has 5, 4 and 2 W; nobody has measured it for this program. The radio keeps its maker’s firmware, so the buttons and menus of MIKA and KITSUNE are not on it.'],['Files','.img files are CHIRP’s: open them here, and open files saved here in CHIRP as Radtel RT-470X. The full backup from the Firmware page opens here as well.']],
});
})();
