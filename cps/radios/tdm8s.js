// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The KITSUNE Project
// TIDRADIO TD-M8S with the firmware of its maker: 22 channels of 16 bytes from address 0, settings at 0x2b0 and 0x2c0, and from 0x370 on
// the calibration, which is never written. Seen in a real radio's memory and in what its maker's program (T20 FRS) reads and writes.
// CHIRP opens it as a BF-888, whose channels begin at 0x10 and whose second group of settings is at 0x3c0: the calibration here.
// The TD-V2 is such a BF-888. Channels, tones, settings and cable are the same on both, so they are here once, in cable888(): V says where the
// radio has them and what its texts are. tdv2.js has the other V.
const cable888=V=>{
'use strict';
const NCH=V.nch,BL=8,SIZE=0x3e0,FIRST=V.first,CEND=FIRST+16*NCH,SET=0x2b0,S2=V.set2,CAL=V.cal,o=i=>FIRST+16*i,cal=i=>i>=CAL[0]&&i<CAL[1];
const bcd=(d,a)=>{let v=0;for(let k=3;k>=0;k--){const x=d[a+k];if((x&15)>9||x>>4>9)return 0;v=v*100+(x>>4)*10+(x&15)}return v},wbcd=(a,v)=>{for(let k=0;k<4;k++){const x=v%100;img[a+k]=Math.floor(x/10)<<4|x%10;v=Math.floor(v/100)}};
const can=f=>f>=40000000&&f<=48000000;
// A tone is decimal digits, 1413 for 141.3 Hz; with 0x8000 a DCS code, with 0x4000 as well an inverted one
const dig=(v,n)=>{let r=0;for(let k=n-1;k>=0;k--){const x=v>>4*k&15;if(x>9)return-1;r=r*10+x}return r},und=v=>{let r=0;for(let k=0;k<4;k++){r|=v%10<<4*k;v=Math.floor(v/10)}return r};
const tin=v=>{if(v===65535||v===0)return'';if(v&0x8000){const x=v&0xfff;return/^[0-7]{3}$/.test(x.toString(16).padStart(3,'0'))?'D'+x.toString(16).padStart(3,'0')+(v&0x4000?'I':'N'):''}const x=dig(v,4);return x<0?'':(x/10).toFixed(1)};
const tout=s=>{const v=tenc(s||'');if(!v)return 65535;const k=v>>12,x=v&4095;return k===1?und(x):(k===3?0xc000:0x8000)|parseInt(x.toString(8),16)};
// The radio has no names. In the list a channel is called what it is on FRS, or by its frequency
function called(rx,tx){const d=rx-46255000,e=rx-46756250;if(d>=0&&d<=17500&&d%1250===0){const n=d/1250,c=n%2?(n+1)/2:15+n/2;return tx===rx+500000&&c>14?`GMRS ${c}R`:'FRS '+c}return e>=0&&e<=15000&&e%2500===0?'FRS '+(8+e/2500):mhz(rx)}
const hasCh=i=>bcd(img,o(i))>0;
// Byte 12: 16 left out of the scan, 8 High, 4 narrow, 1 no busy lock
function getCh(i){const a=o(i),rx=bcd(img,a),tx=bcd(img,a+4),f=img[a+12];
 return{name:called(rx,tx),rx,tx,perm:tx?0:1,mode:'FM',narrow:!!(f&4),rxt:tin(rd16(a+8)),txt:tin(rd16(a+10)),high:!!(f&8),mid:false,scan:!(f&16),busy:!(f&1)}}
function setCh(i,c){const a=o(i);if(!hasCh(i)){img.fill(255,a,a+16);img[a+12]=0}
 wbcd(a,c.rx);if(c.perm===1||!c.tx)img.fill(255,a+4,a+8);else wbcd(a+4,c.tx);
 for(const[at,t]of[[a+8,c.rxt],[a+10,c.txt]])if(tin(rd16(at))!==(t||''))wr16(at,tout(t));
 img[a+12]=img[a+12]&0xe2|(c.scan?0:16)|(c.high||c.mid?8:0)|(c.narrow?4:0)|(c.busy?0:1)}
const delCh=i=>wipe(o(i),16),dupCh=(i,j)=>{img.copyWithin(o(j),o(i),o(i)+16)};
const swapCh=(a,b)=>{const t=img.slice(o(a),o(a)+16);img.copyWithin(o(a),o(b),o(b)+16);img.set(t,o(b))};
/* ---------- files ---------- */
const none=(d,a,n)=>d.subarray(a,a+n).every(x=>x===255);
// The settings where this radio has them. All of these radios answer the cable with the same name, so only the memory tells which one it is: the TD-M8S has
// settings at 0x2c0 and a channel at 0; the TD-V2 has settings at 0x3c0, nothing at 0, and its name, backwards, at 0x3d0, where its maker's program writes it.
// In doubt it is a TD-M8S: what is written there never touches the calibration of either one
const NAMED=[0,0,0xf7,0x37,0x30,0x31,0x33,0x50],named=d=>NAMED.every((x,i)=>d[0x3d0+i]===x);
const sets=(d,a)=>d[SET]<2&&d[SET+1]<2&&d[SET+2]<2&&d[SET+3]<2&&d[SET+4]<6&&d[a]<4&&d[a+1]<10&&d[a+2]<4&&d[a+3]<11;
const kind=d=>{const v2=sets(d,0x3c0)&&(named(d)||!can(bcd(d,0)));return sets(d,0x2c0)&&!(v2&&named(d))?'tdm8s':v2?'tdv2':''},layout=d=>kind(d)===V.id;
const chans=d=>{let has=0,bad=0;for(let i=0;i<NCH;i++){if(none(d,o(i),4)||!(d[o(i)]|d[o(i)+1]|d[o(i)+2]|d[o(i)+3]))continue;can(bcd(d,o(i)))?has++:bad++}return bad?-1:has};
function parse(d){const ex=chirpNotes(d,SIZE);if(d.length!==SIZE&&!ex||d.length<SIZE)return null;const s=d.slice(0,SIZE);
 return chans(s)>0&&(layout(s)||V.bare(s,none,named))?{img:s,extra:ex}:null}
const build=m=>chirpFile(m,extra||{mem_extra:{},rclass:'H777Radio',vendor:'Baofeng',model:'BF-888',variant:'',chirp_version:'next-20261120'});
/* ---------- settings ---------- */
// heading, rows: name, address, choices (0: on or off), then the bit if it isn't the whole byte
const L=t=>t.map((x,i)=>[i,x]);
const SETS=[['Receiving',[['Squelch',S2+1,L(['0 (open)',1,2,3,4,5,6,7,8,9])],['Scan',0x2b2,0]]],
 ['Transmitting',[['Time limit',S2+3,L(['Off','30 s','1 min','1 min 30 s','2 min','2 min 30 s','3 min','3 min 30 s','4 min','4 min 30 s','5 min'])],['VOX',0x2b3,0],['VOX level',0x2b4,L([0,1,2,3,4,5])],['No VOX while receiving',0x2b5,0],['Doesn’t transmit when the battery is low',0x2b7,0],['Doesn’t transmit when the voltage is too high',0x2b6,0]]],
 ['Sounds',[['Startup beep',null],['Key beep',S2,0,0],['Voice prompts',0x2b0,0],['Language',0x2b1,L(['English','Chinese'])]]],
 ['Radio',[['Battery saver',S2,0,1],['Sounds an alarm it receives',0x2b8,0]]]];
const SIDE=S2+2,KEYS=L(['Nothing','Monitor','Power: High or Low','Alarm']);
const at=r=>[r[1],r[3]??0,r[3]===undefined?8:1],gbit=([a,l,n],m=img)=>m[a]>>l&(1<<n)-1,pbit=([a,l,n],v)=>{const k=(1<<n)-1<<l;img[a]=img[a]&~k|v<<l&k};
const hasSet=()=>layout(img),missing=(m,h)=>page(m,el('h2',{textContent:h}),el('p',{textContent:'This file has no radio settings in it. Read the radio first.'}));
const pickOf=(v,c,to)=>sl(v,c.some(([k])=>k===v)?c:[[v,`as on the radio (${v})`],...c],to);
function ctl(r){if(r[1]===null)return noSound(V.start);const w=at(r),v=gbit(w),to=x=>{pbit(w,+x);touch();draw()};
 return r[2]?pickOf(v,r[2],to):el('input',{type:'checkbox',checked:v===1,onchange(e){to(e.target.checked?1:0)}})}
function settings(m){if(!hasSet())return missing(m,'Settings');
 page(m,...SETS.flatMap(([h,R])=>[el('h2',{textContent:h}),el('fieldset',{},...R.flatMap(r=>field(r[0],ctl(r))))]),
  el('p',{className:'note',textContent:'These are all the settings its maker’s program has. Power, width, tones and busy lock belong to a channel.'}),
  el('p',{className:'note',textContent:'Write radio sends the settings together with the channels.'}))}
function buttons(m){if(!hasSet())return missing(m,'Buttons');
 page(m,el('h2',{textContent:'Buttons'}),keygrid([['Side key',SIDE,'Not known']],b=>pickOf(img[b],KEYS,v=>{img[b]=+v;touch();draw()})),
  el('p',{className:'note',textContent:'The radio keeps its maker’s firmware, so this is the only button that can be changed, and only to what is in the list. As on MIKA and KITSUNE radios it would be Power.'+V.keys}))}
/* ---------- cable ---------- */
const HELLO=[...'PROGRAM'].map(c=>c.charCodeAt(0)),ACK=[6];
const LOST='No answer from the radio. Switch it off, push the plug all the way in, switch it on, '+V.wait+', and try again.';
let other='',garbled='';const text=b=>String.fromCharCode(...b).replace(/[^ -~]+/g,' ').trim(),hex=b=>[...b].map(x=>x.toString(16).padStart(2,'0')).join(' ');
// What happened on the cable, one line for each greeting, for the message when something stops
let log=[],t0=0;const note=t=>{log.push(`${((Date.now()-t0)/1000).toFixed(1)} s: ${t}`);if(log.length>30)log.splice(8,1)},came=r=>r.length?hex(r):'nothing',trail=()=>'\n\nIf it happens again, please send this along:\n'+log.join('\n');
// After a session a real one kept silent for a while, or answered garbled: WGRA7 for P3107, and 04 for 06. Switched on, it always answered cleanly. Only a clean answer
// counts, since what comes or goes garbled can't be trusted. A garbled name keeps its end, f7 00 00: that is no other radio
async function knock(){other=garbled='';await xf([2],0,1,true);await nap(100);const h=await xf(HELLO,1,700,true);if(h[0]!==6){note(`greeting ${came(h)}`);return false}
 const id=await xf([2],8,1500,true),name=/^P3107/.test(text(id));if(!name&&id.length>4){if(id.length===8&&id[5]===0xf7&&!id[6]&&!id[7])garbled=text(id);else other=`This radio calls itself “${text(id)||'?'}”, and not P3107 as the ${V.short} does. Its answer: ${hex(id)}`}
 const ok=id.length>4?await xf(ACK,1,700):[];note(`greeting ${came(h)}, name ${came(id)}, ${came(ok)}`);return name&&ok[0]===6}
const E=async()=>{const r=await xf([0x45],1,1000,true);note(`end ${came(r)}`)};
const enter=async n=>{for(let t=0;t<n;t++){if(stop)throw new Err('');if(await knock())return true;if(other)throw new Err(other+'\n\nIt is left alone. Nothing was changed.');try{await xf([0x45],0,1)}catch(e){}await nap(500)}return false};
let cable='';const open=(p,two)=>{cable=p;return api(`/open?baud=9600${two?'&stop=2':''}&port=`+encodeURIComponent(p))};
const bye=async()=>{try{await xf([0x45],0,1)}catch(e){}try{await api('/close')}catch(e){}};
async function rd(a){const h=[0x57,a>>8,a&255,BL];for(let t=0;t<4;t++){const r=await xf([0x52,a>>8,a&255,BL],BL+4,700,true);if(r.length===BL+4&&h.every((x,i)=>x===r[i])){const k=await xf(ACK,1,500);if(k[0]===6)return r.slice(4);note(`read ${a.toString(16)} ends with ${came(k)}`)}else note(`read ${a.toString(16)} ${came(r)}`);await nap(300);await enter(2)}
 throw new Err('The radio stopped answering. Switch it off and on, push the plug all the way in and try again.'+trail())}
// The BF-888 and others say P3107 too: where the settings are tells them apart
let seen='';async function mine(){const d=new Uint8Array(SIZE).fill(255),at=[0,0x2b0,0x2c0,0x3c0,0x3d0];for(const a of at)d.set(await rd(a),a);seen=at.map(a=>`${a.toString(16)}: ${hex(d.subarray(a,a+BL))}`).join('\n');return kind(d)}
async function hello(p){log=[];t0=Date.now();await open(p);if(!await enter(8))throw new Err(garbled?`The radio answers, but garbled: its name came as ${garbled}. Nothing was changed. Switch it off, switch it on, ${V.wait}, and try again.`+trail():LOST);const k=await mine();if(k!==V.id)throw new Err(`This radio answers like a ${V.short}, but its memory is laid out in another way. ${k?`It looks like a ${RADIOS.find(r=>r.id===k).short}: choose that in the menu if it is one. `:''}${V.kin} It is left alone. Nothing was changed.${k?'':'\n\nIf it is a '+V.short+', please send this along:\n'+seen}`)}
async function who(p){await open(p);try{if(!await enter(3))return null;const m=await mine();await bye();return m===V.id?{fw:''}:m||null}catch(e){if(other){await bye();return null}throw e}}
async function readAll(name,f0,f1){const d=new Uint8Array(SIZE);for(let a=0;a<SIZE;a+=BL){if(stop)throw new Err('');if(!(a&31))step(name,f0+(f1-f0)*a/SIZE);d.set(await rd(a),a)}
 if(!layout(d))throw new Err('What the radio sent doesn’t look like a '+V.short+'’s memory, so it is left alone.');return d}
// The channels and the settings, block by block in order, as its maker's program does it. Nothing else: not the password, and never the calibration
const OUT=[...Array(2*NCH).keys()].map(k=>FIRST+k*BL).concat(0x2b0,0x2b8,S2);
// A session is for reading or for writing: its maker's program leaves the first with E, waits for F and begins again before it writes, and CHIRP writes
// in a session of its own too. In the one that has just read, the radio confirms no block.
// A new session: the cable closed and opened as for a new job. If the radio doesn't answer cleanly, whoever holds it switches it off and on
async function fresh(why,two){await E();for(let t=0;t<(two?0:2);t++){await api('/close');await nap(3000);await open(cable);if(await knock())return true;if(garbled||other)await E()}
 await api('/close');const title=$('#dt').textContent,f=$('#dp').value;if(!await ask('Switch the radio off and on',why+'\n\nLeave the cable in. Switch the radio off, switch it on again, '+V.wait+', then choose Continue.',[['Stop',0],['Continue',1,'go']])){note('stopped here');return false}
 busy(title,false);step('Asking the radio again…',f);note('switched off and on');await open(cable,two);return enter(10)}
async function put(d,f0,f1){let k=0,bad=0;const N=OUT.length,wr=()=>step('Writing… Don’t touch the cable.',f0+(f1-f0)*k/N);
 const go=two=>fresh(k?`The radio has taken ${k} of ${N} blocks. It needs a fresh start for the rest.`:'What is on the radio is backed up. Before it takes the changes, it needs a fresh start.',two);
 const part=()=>(k?`The radio took ${k} of ${N} blocks and then no more, so only a part is changed now. Switch it off and on and choose Write radio again. Backups… at the top has the copy from just before.`:'The radio took none of the blocks, so nothing was changed. Switch it off and on and choose Write radio again.')+trail();
 step('Getting the radio ready…',f0);if(!await go())throw new Err(part());
 while(k<N){const a=OUT[k];if(!(k&3))wr();const r=await xf([0x57,a>>8,a&255,BL,...d.slice(a,a+BL)],1,1500,true);if(r[0]===6){k++;bad=0;continue}
  // The same block once more in a new session, and then switched off and on, with two stop bits as its maker's program has them
  note(`block ${a.toString(16)} ${came(r)}`);if(++bad>2||!await go(bad>1))throw new Err(part())}
 note(`all ${N} blocks confirmed`);step('Getting ready to check…',f1);
 if(!await fresh(`The radio has taken and confirmed all ${N} blocks. To check them, it needs a fresh start.`))throw new Err(`The radio confirmed all ${N} blocks, but they aren’t checked yet. Switch it off and on, then choose Write radio once more: if all is well, it says that there is nothing to write.`+trail())}
// Channels and known settings come from the file; everything else stays as it is on the radio. Compared afterwards: what was sent, and the calibration. The rest is
// the radio's own, such as 0x2d0, and may change when it is switched off and on
const KNOWN=[...SETS.flatMap(([,R])=>R).filter(r=>r[1]!==null).map(at),[SIDE,0,8]];
function plan(old){const want=old.slice();want.set(img.subarray(FIRST,CEND),FIRST);if(hasSet())for(const[a,l,n]of KNOWN){const k=(1<<n)-1<<l;want[a]=want[a]&~k|img[a]&k}
 const off=b=>[...want.keys()].filter(i=>want[i]!==b[i]&&(cal(i)||OUT.includes(i&~7))),h2=x=>x.toString(16).padStart(2,'0');if(!off(old).length)return[];
 return[{name:'Channels and settings',size:OUT.length*BL,write:(a,b)=>put(want,a,b),good:b=>!off(b).length,tell:b=>off(b).map(i=>`${i<CEND?`Channel ${(i-FIRST>>4)+1}, byte ${i&15}`:cal(i)?`Calibration, ${h2(i)}`:`Setting ${h2(i)}`}: sent ${h2(want[i])}, came back ${h2(b[i])}`)}]}
addRadio({id:V.id,name:V.name,short:V.short,nch:NCH,nameLen:0,noMid:true,fresh:{rx:46256250,tx:46256250,narrow:true,high:true},ext:'.img',accept:'.img,.bin',setWord:'',modes:[['FM','FM']],tabs:{Settings:settings,Buttons:buttons},
 startText:V.startText,startNote:'Switch the radio on normally and plug in the cable. No keys to hold.',fileHint:V.fileHint,
 how:'Switch the radio on normally, set the volume low and push the plug all the way in. No keys to hold.',after:'Switch the radio off and on before you use it.',
 blank(){return V.blank(new Uint8Array(SIZE).fill(255),NAMED)},parse,build,summary:()=>`${all(NCH,hasCh).length} channels.`,
 hasCh,getCh,setCh,delCh,swapCh,dupCh,sets:()=>[],names:()=>['',''],byName(){},dmrRows:()=>[],
 side(c,up){return[el('fieldset',{},...field('Busy lock',el('input',{type:'checkbox',checked:!!c.busy,onchange(e){c.busy=e.target.checked;up()}})))]},
 notes(c){const n=[],t=c.perm===1?0:c.tx,f=/^FRS (\d+)$/.exec(called(c.rx,c.tx));if(!can(c.rx)||t&&!can(t))n.push('Its maker’s program allows 400 to 480 MHz only.');
  else if(!gmrs(c.rx)||t&&!gmrs(t))n.push(V.offFrs);
  if(t&&t!==c.rx&&gmrs(t))n.push('Repeaters are GMRS: they need a GMRS license and a radio approved for GMRS, which this one isn’t.');
  if(f&&+f[1]>7&&+f[1]<15&&t&&c.high)n.push('FRS 8 to 14 allows half a watt only: set the power to Low.');if(f&&t&&!c.narrow)n.push('FRS is narrow: set the width to 12.5 kHz.');return n},
 fit(c){if(c.mode!=='FM')return c.mode+', which this radio can’t do';if(!can(c.rx)||c.perm!==1&&c.tx&&!can(c.tx))return'outside 400 to 480 MHz';return{...c,high:c.high||c.mid,mid:false}},
 picker:()=>({el:null,say:'This radio has no names, and High and Low only: Medium becomes High, 2 W.',done(){}}),
 problems:()=>[],askWrite:async()=>'all',who,hello,bye,readAll,plan,
 memory:{size:SIZE,unit:BL,read:i=>rd(i*BL),why:'Do this once, before you change anything. It holds the calibration, which is unique to your radio.',say:'This reads channels, settings and the calibration. The firmware isn’t in it.'},
 noFw:'There is no KITSUNE firmware for this radio, and nothing here installs one. No update mode is known: its maker’s program only reads and writes channels, settings and calibration. It keeps the firmware it came with.',
 help:V.help,
});
};
cable888({id:'tdm8s',name:'TIDRADIO TD-M8S',short:'TD-M8S',nch:22,first:0,set2:0x2c0,cal:[0x370,0x3e0],
 // A file without settings: a new list that was saved
 bare:(d,none)=>none(d,0x160,0x3e0-0x160),blank:d=>d,wait:'wait until it has said its channel',
 start:'No switch: its maker’s firmware has none. The voice says the channel when you switch it on',keys:' The channel buttons + and − are fixed.',kin:'The Baofeng BF-888 and its relatives do that.',
 startText:'For the 22-channel TD-M8S with the firmware it came with. Opens the .img files CHIRP saves for it as Baofeng BF-888, and shows all 22 channels; CHIRP shows 16.',
 fileHint:'A TD-M8S .img file starts at 992 bytes. Files of a TD-V2 or a real BF-888 can’t be opened here: their memory is laid out in another way.',
 offFrs:'The radio is made and approved for FRS. How well it works on other frequencies isn’t known.',
 help:[['Changing channels on a TD-M8S','Switch the radio on normally, then Read radio, edit, Write radio.','While it writes, the program may ask you to switch the radio off and on, once or twice. Leave the cable in, and choose Continue when the radio has said its channel.','The radio has no screen and no names. The list calls a channel by its FRS number, or by its frequency.','It has two powers. High is up to 2 W. FRS 8 to 14 has to stay on Low, which keeps it within half a watt there, by the radio’s FCC approval.','The calibration is in the backup, but it is never written.'],
  ['At the radio','VOX: go to channel 5 and switch the radio off. Hold PTT and channel − while switching it on, until the voice says on or off.','Scan: the same on channel 16. These are the steps its maker gives; the switches on the Settings page do the same.'],
  ['CHIRP and this radio','Don’t change this radio’s settings in CHIRP. It has no entry of its own there, and as a BF-888 it is read wrongly: CHIRP’s channel 1 is channel 2 on the radio, channels 1 and 18 to 22 are missing, and beep, battery saver, squelch, side key and time limit are not settings but the radio’s calibration.','Its cable answers like a BF-888 and a TD-V2. The program looks at the memory to tell them apart. A Baofeng radio that uses the program “T20 FRS” is probably the same inside.'],['Files','.img files are CHIRP’s: open them here. Files saved here open in CHIRP as Baofeng BF-888, with the faults above.']],
});
