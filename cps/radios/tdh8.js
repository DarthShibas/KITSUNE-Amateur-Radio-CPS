// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The KITSUNE Project
// TIDRADIO TD-H8, first and second generation, with the firmware of its maker: 199 channels of 16 bytes, their names, bitmaps of the ones in use and in the scan,
// settings, 25 FM stations, keys, start text and DTMF codes. The file is what CHIRP's .img files have: 8 bytes of the radio's answer first, so an address here is 8 higher
// than on the radio, and it ends at 0x1f00 there. Behind that is the power calibration of this one radio: only the full backup has it, and nothing here writes it.
// Layout and cable commands as published for this radio. The TD-H3 and the third generation of the TD-H8 answer to another greeting and have another layout.
(()=>{
'use strict';
const NCH=199,BL=32,END=0x1f00,SIZE=END+8,ROM=0x2000,o=i=>0x18+16*i,nm=i=>0xd48+16*i,USED=0x1a08,SCAN=0x1a28,SET=0xca8,FM=0xcd8,NFM=25,FMAP=0x1b78,FMV=0x1b38,MSG=0x1c08,KEY=0x1cc8,ID=0x1e28,GRP=0x1e31,CODE=k=>0x1e38+16*k,VFO=[0x1b58,0x1b68];
const bcd=(d,a)=>{let v=0;for(let k=3;k>=0;k--){const x=d[a+k];if((x&15)>9||x>>4>9)return 0;v=v*100+(x>>4)*10+(x&15)}return v},wbcd=(a,v)=>{for(let k=0;k<4;k++){const x=v%100;img[a+k]=Math.floor(x/10)<<4|x%10;v=Math.floor(v/100)}};
const RX=[[13600000,17400000],[40000000,52000000]],can=f=>RX.some(([a,b])=>f>=a&&f<=b);
const bit=(d,m,i)=>d[m+(i>>3)]>>(i&7)&1,put1=(m,i,v)=>{const k=1<<(i&7),a=m+(i>>3);img[a]=v?img[a]|k:img[a]&~k};
// The radio works in one of three modes and answers with it: P31183 is the open one, P31184 GMRS, P31185 amateur radio. In GMRS there is no Medium, and 1 is High
const IDENT=[0x50,0x33,0x31,0x31,0x38],mode=d=>IDENT.every((x,i)=>d[i]===x)&&d[5]>=0x33&&d[5]<=0x35?d[5]-0x33:-1,gm=(d=img)=>mode(d)===1;
// A tone is decimal digits, 1413 for 141.3 Hz; with 0x8000 a DCS code, with 0x4000 as well an inverted one
const dig=(v,n)=>{let r=0;for(let k=n-1;k>=0;k--){const x=v>>4*k&15;if(x>9)return-1;r=r*10+x}return r},und=v=>{let r=0;for(let k=0;k<4;k++){r|=v%10<<4*k;v=Math.floor(v/10)}return r};
const tin=v=>{if(v===65535||v===0)return'';if(v&0x8000){const x=(v&0xfff).toString(16).padStart(3,'0');return/^[0-7]{3}$/.test(x)?'D'+x+(v&0x4000?'I':'N'):''}const x=dig(v,4);return x<0?'':(x/10).toFixed(1)};
const tout=s=>{const v=tenc(s||'');if(!v)return 65535;const k=v>>12,x=v&4095;return k===1?und(x):(k===3?0xc000:0x8000)|parseInt(x.toString(8),16)};
const isCh=(d,i)=>!!bit(d,USED,i)&&d[o(i)]!==255&&bcd(d,o(i))>0,hasCh=i=>isCh(img,i);
// Byte 13: 4 busy lock, the upper two bits PTT ID. Byte 14, bits 4 and 5: 0 Low, 1 Medium, 2 High; 8 narrow; bits 0 and 1 the direction of a shift
function getCh(i){const a=o(i),tx=bcd(img,a+4),p=img[a+14]>>4&3,g=gm();
 return{name:gname(nm(i),8),rx:bcd(img,a),tx,perm:tx?0:1,mode:'FM',narrow:!!(img[a+14]&8),rxt:tin(rd16(a+8)),txt:tin(rd16(a+10)),high:g?p>0:p>1,mid:!g&&p===1,scan:!!bit(img,SCAN,i),busy:!!(img[a+13]&4),pid:img[a+13]>>6}}
function setCh(i,c){const a=o(i),was=hasCh(i)?getCh(i):null;if(!was){img.fill(0,a,a+16);img.fill(255,a+8,a+12);img.fill(0,nm(i),nm(i)+8)}
 wbcd(a,c.rx);if(c.perm===1||!c.tx){if(!was||was.tx)img.fill(255,a+4,a+8)}else wbcd(a+4,c.tx);if(!was||was.tx!==c.tx||was.rx!==c.rx)img[a+14]&=0xfc;
 for(const[at,t]of[[a+8,c.rxt],[a+10,c.txt]])if(tin(rd16(at))!==(t||''))wr16(at,tout(t));
 if(!was||was.high!==c.high||was.mid!==c.mid)img[a+14]=img[a+14]&0xcf|(gm()?+(c.high||c.mid):c.high?2:c.mid?1:0)<<4;
 img[a+14]=img[a+14]&0xf7|(c.narrow?8:0);if(c.busy!==undefined)img[a+13]=img[a+13]&0xfb|(c.busy?4:0);if(c.pid!==undefined)img[a+13]=img[a+13]&0x3f|(c.pid&3)<<6;
 put1(USED,i,1);put1(SCAN,i,c.scan);if(!was||c.name!==was.name)pname(nm(i),8,c.name||'',0)}
const delCh=i=>{wipe(o(i),16);wipe(nm(i),8);put1(USED,i,0);put1(SCAN,i,0)};
const dupCh=(i,j)=>{img.copyWithin(o(j),o(i),o(i)+16);img.copyWithin(nm(j),nm(i),nm(i)+8);for(const m of[USED,SCAN])put1(m,j,bit(img,m,i))};
function swapCh(a,b){for(const[f,n]of[[o,16],[nm,8]]){const t=img.slice(f(a),f(a)+n);img.copyWithin(f(a),f(b),f(b)+n);img.set(t,f(b))}for(const m of[USED,SCAN]){const t=bit(img,m,a);put1(m,a,bit(img,m,b));put1(m,b,t)}}
/* ---------- files ---------- */
const none=(d,a,n)=>d.subarray(a,a+n).every(x=>x===255);
const sane=d=>d[SET+9]<10&&d[SET+12]<6&&d[SET+13]<5&&d[SET+14]<3&&d[SET+8]>>4<8&&(d[SET+8]&15)<8;
const looks=d=>{let bad=0;for(let i=0;i<NCH;i++)if(bit(d,USED,i)){const f=bcd(d,o(i));if(!(f>=10000000&&f<=60000000))bad++}return bad<=2&&sane(d)};
const RCL=['TDH8','TDH8_GMRS','TDH8_HAM'],MODEL=['TD-H8','TD-H8-GMRS','TD-H8-HAM'];
// A .img of a TD-H3 or of a third-generation TD-H8 begins with the same letters, but is longer. A full backup is the radio's 8 KB without the answer in front: the settings have the mode as well
function parse(d){if(d.length===ROM){const s=new Uint8Array(SIZE);s.set(d.subarray(0,END),8);s.set([...IDENT,0x33+(s[SET]&8?1:s[SET]&16?2:0),255,255]);return looks(s)&&KEYS.length>Math.max(...s.subarray(KEY,KEY+6))&&all(NCH,i=>isCh(s,i)).length?{img:s,extra:null}:null}
 if(d.length<SIZE||mode(d)<0)return null;const ex=chirpNotes(d,SIZE,SIZE);if(d.length>SIZE&&!ex||ex&&!/^TD-H8/.test(ex.model||''))return null;const s=d.slice(0,SIZE);return looks(s)||ex&&none(s,SET,16)?{img:s,extra:ex}:null}
// A station that was deleted on the page has no frequency, but is still marked: here the mark goes too
function fmFix(d){for(let i=0;i<NFM;i++)if(bit(d,FMAP,i)&&!bcd(d,FM+4*i)){d.fill(255,FM+4*i,FM+4*i+4);d[FMAP+(i>>3)]&=~(1<<(i&7))}return d}
const build=m=>{const k=Math.max(0,mode(m));return chirpFile(fmFix(m.slice()),extra||{mem_extra:{},rclass:RCL[k],vendor:'TIDRADIO',model:MODEL[k],variant:'',chirp_version:'next-20261120'})};
function blankImg(){const d=new Uint8Array(SIZE).fill(255);d.set([...IDENT,0x33,255,255]);d.fill(0,USED,USED+25);d.fill(0,SCAN,SCAN+25);d.fill(0,FMAP,FMAP+4);return d}
/* ---------- settings ---------- */
// heading, rows: name, address, choices (0: on or off), then the lowest bit and the number of bits. Or a kind: see ctl
const L=t=>t.map((x,i)=>[i,x]),S=n=>SET+n,KEYS=L(['Nothing','FM broadcast','Flashlight','Monitor','Repeater tone','Alarm','Weather']),PID=L(['Off','At the start','At the end','Both']);
const SETS=[['Receiving',[['Squelch',S(9),L(['0 (open)',1,2,3,4,5,6,7,8,9]),0,8],['Dual watch',S(3),0,2,1],['Scan resumes',S(1),L(['After some seconds','After the signal','Never: stays on a signal']),6,2],['Side A works with',S(2),L(['Frequencies','Frequencies and channels','Channels']),0,2],['Side B works with',S(3),L(['Frequencies','Frequencies and channels','Channels']),0,2],['Channels only',S(15),0,7,1],['Sync (the radio’s menu calls it that)',S(2),[[0,'On'],[1,'Off']],6,1]]],
 ['FM broadcast',[['A signal interrupts FM broadcast',S(2),0,3,1],['FM broadcast shows',S(2),L(['A frequency','The station list']),7,1],['Tuned to, MHz',FMV,'fm']]],
 ['Transmitting',[['PTT transmits on',S(0),L(['The selected side','The side that received last']),0,1],['VOX',S(7),[[0,'Off'],...[1,2,3,4,5].map(i=>[i,i+' of 5'])],0,3],['VOX ends after',S(14),L(['1 s','2 s','3 s']),0,8],['Roger beep',S(7),0,5,1]]],
 ['Sounds',[['Startup beep',null],['Key beep',S(1),0,2,1],['Voice prompts',S(1),0,0,1]]],
 ['Screen',[['Light goes off after',S(13),L(['Always on','5 s','10 s','15 s','30 s']),0,8],['Light while receiving',S(0),0,6,1],['Light while transmitting',S(0),0,7,1],['Channels on side A show',S(2),L(['Frequency','Name']),2,1],['Channels on side B show',S(3),L(['Frequency','Name']),4,1],['Start picture',S(3),L(['Off','Your text','Logo']),6,2],['Start text, line 1',MSG,'text'],['Start text, line 2',MSG+16,'text'],['Start text, line 3',MSG+32,'text']]],
 ['Radio',[['Battery saver',S(12),L(['Off','1:1','1:2','1:3','1:4','1:8']),0,8],['Keys lock by themselves',S(1),0,4,1],['Breathing lamp',S(15),L(['Off','5 s','10 s','15 s','30 s']),4,3]]],
 ['Codes with DTMF',[['Own ID',ID,'code',3],['Group code',GRP,[[255,'Off'],[0,'None'],[14,'*'],[15,'#'],[10,'A'],[11,'B'],[12,'C'],[13,'D']],0,8],...[1,2,3,4,5,6,7,8].map((n,k)=>['Code '+n,CODE(k),'code',7]),['PTT ID, at the start',CODE(9),'code',7],['PTT ID, at the end',CODE(10),'code',7]]],
 ...VFO.map((a,k)=>{const V=`VFO ${'AB'[k]}: `;return['VFO '+'AB'[k],[[V+'power',a+14,'power'],[V+'width',a+14,L(['25 kHz, wide','12.5 kHz, narrow']),3,1],[V+'step',S(8),L([2.5,5,6.25,10,12.5,25].map(x=>x+' kHz')),k?0:4,4],[V+'busy lock',a+13,0,2,1],[V+'PTT ID',a+13,PID,6,2]]]})];
const LEN={fm:4,text:16,code:7},ROWS=SETS.flatMap(([,R])=>R).filter(r=>r[1]!==null),span=r=>r[2]==='code'?r[3]:LEN[r[2]]||0,at=r=>r[2]==='power'?[r[1],4,2]:[r[1],r[3],r[4]];
const gbit=([a,l,n],m=img)=>m[a]>>l&(1<<n)-1,pbit=([a,l,n],v)=>{const k=(1<<n)-1<<l;img[a]=img[a]&~k|v<<l&k},done=()=>{touch();draw()};
const hasSet=()=>!blank(SET,16),missing=(m,h)=>page(m,el('h2',{textContent:h}),el('p',{textContent:'This file has no radio settings in it. Read the radio first.'}));
const pickOf=(v,c,to)=>sl(v,c.some(([k])=>k===v)?c:[[v,`as on the radio (${v})`],...c],to),DT='0123456789ABCD*#';
// A code that is all zeros is an empty one: so the radio comes from the factory
const codeAt=(a,n)=>{const s=[];for(let i=0;i<n&&img[a+i]<16;i++)s.push(DT[img[a+i]]);return a!==ID&&s.length===n&&s.every(c=>c==='0')?'':s.join('')};
function ctl(r){const[,a,k,n]=r;if(a===null)return noSound('No switch: none is known in its maker’s firmware');
 if(k==='text')return inp(gname(a,16),v=>{pname(a,16,v,0);done()},{maxLength:16});
 if(k==='fm')return inp((bcd(img,a)/10).toFixed(1),v=>{const f=fmHz(v);if(f===null)return false;wbcd(a,f);done()},{inputMode:'decimal'});
 if(k==='code')return inp(codeAt(a,n),v=>{v=v.trim().toUpperCase();const x=[...v].map(c=>DT.indexOf(c)),max=a===ID?10:16;if(v.length>n||x.some(c=>c<0||c>=max)||a===ID&&v.length!==n){say(a===ID?'The ID has 3 digits.':`Up to ${n} of 0 to 9, A to D, * and #.`);return false}for(let i=0;i<n;i++)img[a+i]=i<x.length?x[i]:255;done()},{maxLength:n});
 const w=at(r),v=gbit(w),to=x=>{pbit(w,+x);done()};if(k==='power')return pickOf(v,gm()?[[1,'High'],[0,'Low']]:[[2,'High'],[1,'Medium'],[0,'Low']],to);
 return k?pickOf(v,k,to):el('input',{type:'checkbox',checked:v===1,onchange(e){to(e.target.checked?1:0)}})}
function settings(m){if(!hasSet())return missing(m,'Settings');
 page(m,el('p',{className:'note',textContent:`When this file was read, the radio was in its ${['open','GMRS','amateur radio'][Math.max(0,mode(img))]} mode. That is chosen on the radio, and this program never changes it.`}),
  ...SETS.flatMap(([h,R])=>[el('h2',{textContent:h}),el('fieldset',{},...R.flatMap(r=>field(r[0],ctl(r))))]),
  el('p',{className:'note',textContent:'Only in the radio’s own menu, because where its firmware keeps them isn’t confirmed for this radio: transmit time limit, microphone gain, language, Bluetooth, the tail tone, the pitch of the repeater tone and the kind of alarm. The frequencies and shifts of the VFOs are set on the radio too. All of them stay as they are.'}),
  el('p',{className:'note',textContent:'Power, width, tones, busy lock and PTT ID belong to a channel. Write radio sends the settings together with the channels.'}))}
const BTNS=[['Top key',KEY,KEY+3],['Side key 1 (PF1)',KEY+1,KEY+4],['Side key 2 (PF2)',KEY+2,KEY+5]];
function buttons(m){if(!hasSet())return missing(m,'Buttons');
 page(m,el('h2',{textContent:'Buttons'}),keygrid(BTNS,b=>pickOf(img[b],KEYS,v=>{img[b]=+v;done()})),
  el('p',{className:'note',textContent:'The radio keeps its maker’s firmware, so only these keys can be changed, and only to what is in the lists. Of the buttons of MIKA and KITSUNE radios it has Weather and Monitor, but not Power and Spectrum.'}))}
const fmradio=m=>fmpage(m,{n:NFM,fa:i=>FM+4*i+2,na:()=>FM,nl:0,pad:32,get:i=>bit(img,FMAP,i)?bcd(img,FM+4*i):0,put:(i,f)=>{wbcd(FM+4*i,f);put1(FMAP,i,1)},ok:()=>true,first(){},note:'',
 how:'The radio has 25 places for stations and keeps no names for them. FM broadcast is on the key that the Buttons page has it on.'});
/* ---------- cable ---------- */
// PVOJH and two more bytes: the first of them tells which radio is meant
const HI=x=>[0x50,0x56,0x4f,0x4a,0x48,x,0x14],LOST='No answer from the radio. Switch it off, push the plug all the way in, switch it on, turn the volume up and wait until it shows its frequencies. No station should be on the air on the frequency it is on.';
const text=b=>String.fromCharCode(...b).replace(/[^ -~]+/g,' ').trim(),OTHER={0x3c:'a third-generation TD-H8',0x5c:'a TD-H3'};
let ident=null,PORT='',deny=false;
async function knock(){ident=null;const r=await xf(HI(0x1c),1,900,true);if(r[0]!==6)return false;const id=await xf([2],8,1000,true);if(id.length!==8)return false;
 if(mode(id)<0)throw new Err(`This radio calls itself “${text(id)||'?'}”, and not P31183, P31184 or P31185 as the TD-H8 does. It is left alone. Nothing was changed.`);
 if((await xf([6],1,900))[0]!==6)return false;ident=id;return true}
const open=p=>{PORT=p;return api('/open?baud=38400&port='+encodeURIComponent(p))},leave=async()=>{try{await xf([0x45],1,300)}catch(e){}},bye=async()=>{await leave();try{await api('/close')}catch(e){}};
async function hello(p){deny=false;await open(p);for(let t=0;t<6;t++){if(stop)throw new Err('');if(await knock())return;await nap(700)}
 for(const x of[0x3c,0x5c])if((await xf(HI(x),1,900,true))[0]===6){await leave();throw new Err(`This is ${OTHER[x]}. Its memory is laid out in another way, so it is left alone. Nothing was changed.`)}throw new Err(LOST)}
async function who(p){await open(p);for(let t=0;t<3;t++){if(stop)throw new Err('');try{if(await knock()){await bye();return{fw:''}}}catch(e){if(!e.message)throw e;await bye();return null}await nap(500)}return null}
const sum=b=>b.reduce((s,v)=>s+v,0)&255;
async function once(a){const r=await xf([0x52,a>>8,a&255,BL],BL+5,1200,true);return r.length===BL+5&&r[0]===0x57&&r[1]===a>>8&&r[2]===(a&255)&&r[3]===BL&&sum(r.slice(4,4+BL))===r[4+BL]?r.slice(4,4+BL):null}
async function rd(a,n=5){for(let t=0;t<n;t++){if(stop)throw new Err('');const r=await once(a);if(r)return r;await nap(300);if(t)for(let k=0;k<3&&!await knock();k++)await nap(700)}
 throw new Err('The radio stopped answering. Switch it off and on, push the plug all the way in and try again.')}
async function readAll(name,f0,f1){const d=new Uint8Array(SIZE);for(let a=0;a<END;a+=BL){if(stop)throw new Err('');if(!(a&0xff))step(name,f0+(f1-f0)*a/END);d.set(await rd(a),8+a)}d.set(ident);
 if(!looks(d))throw new Err('What the radio sent doesn’t look like a TD-H8’s memory, so it is left alone.');return d}
// The full backup goes on behind 0x1f00, where CHIRP stops. Whether every firmware gives that part away isn't known: if not, the rest is saved, and the message says what is missing
async function whole(i){const a=i*BL;if(a<END)return rd(a);if(!deny)try{return await rd(a,3)}catch(e){if(stop)throw e;deny=true}return new Uint8Array(BL).fill(255)}
// 14 pairs of a low and a high value, and 85 further on
const cal=d=>{let n=0;for(let i=0;i<14;i++){const l=d[0x1f50+i],h=d[0x1f60+i];if(l>=10&&l<h&&h<=199)n++}return d[0x1ff0]===0x85&&n>=10};
const more=d=>cal(d)?'The factory power settings of this radio are in it, and they look right.\n\nThey belong to this one radio. If you have more than one TD-H8, choose Show it and add the radio’s name to the name of the file now.':
 `NOT COMPLETE: ${deny?'the radio didn’t hand over its factory power settings.':'the part with the factory power settings doesn’t look as expected.'} Channels and settings are saved. But this backup can’t bring the power settings back, so don’t put other firmware on this radio on the strength of it.`;
/* Writing: as CHIRP does it, in a session of its own, everything from 0 to 0x1eff in order, and nothing behind that. What isn't known goes back as it was read from this radio.
   After a session the radio starts again. If it stays silent, whoever holds it switches it off and on */
async function anew(f,first,after){const title=$('#dt').textContent;await leave();try{await api('/close')}catch(e){}for(let k=4;k>0;k--){if(stop)throw new Err('');step(`${first} Waiting ${k} s…`,f);await nap(1000)}
 for(let still='';;still=' still'){await open(PORT);step('Asking the radio again…',f);for(let t=0;t<5;t++){if(await knock())return true;await nap(1500)}await api('/close');
  if(!await ask('Switch the radio off and on',`The radio${still} doesn’t answer. ${after}\n\nLeave the cable in. Switch the radio off and on, wait until it shows its frequencies, then choose Continue.`,[['Stop',0],['Continue',1,'go']]))return false;busy(title,false)}}
async function put(d,f0,f1){const old=mode(d);if(!await anew(f0,'What is on the radio is backed up.','Nothing was changed so far.'))throw new Err('Stopped. Nothing was changed.');
 if(mode(ident)!==old)throw new Err('The radio isn’t in the mode any more in which it was read. Nothing was changed. Choose Write radio again.');
 for(let a=0,bad=0;a<END;){if(!(a&0xff))step('Writing… Don’t touch the cable.',f0+(f1-f0)*a/END);const b=d.slice(8+a,8+a+BL),r=await xf([0x57,a>>8,a&255,BL,...b,sum(b)],1,1500,true);if(r[0]===6){a+=BL;bad=0;continue}
  await nap(500);if(++bad<3&&await knock().catch(()=>false))continue;
  throw new Err(a?`The radio stopped confirming after ${a/BL} of ${END/BL} blocks, so only a part is changed now. Switch it off and on and choose Write radio again. Backups… at the top has the copy from just before.`:'The radio didn’t take the first block. Nothing was changed. Switch it off and on and choose Write radio again.')}
 if(!await anew(f1,'Everything is sent. The radio starts again.','Everything was sent, but it isn’t checked yet.'))throw new Err('Everything was sent, but it wasn’t checked. To check it later, choose Write radio once more: if all is well, it says that there is nothing to write.')}
// Whole pieces that come from the file: address, length, name
const PARTS=[[FM,4*NFM,'FM stations'],[KEY,6,'Buttons']],HEX=(d,a,n)=>[...d.subarray(a,a+n)].map(x=>x.toString(16).padStart(2,'0')).join(' ');
function differs(want,now){const T=[],same=(a,n)=>{for(let k=0;k<n;k++)if(want[a+k]!==now[a+k])return false;return true},add=(t,a,n)=>T.push(`${t}: sent ${HEX(want,a,n)}, came back ${HEX(now,a,n)}`);
 for(let i=0;i<NCH;i++){const u=isCh(want,i);if(u!==isCh(now,i)){T.push(`Channel ${i+1}: ${u?'missing':'still there'}`);continue}if(!u)continue;if(!same(o(i),16))add(`Channel ${i+1}`,o(i),16);if(!same(nm(i),8))add(`Name of channel ${i+1}`,nm(i),8);if(bit(want,SCAN,i)!==bit(now,SCAN,i))T.push(`Channel ${i+1}: scan`)}
 for(const[a,n,t]of PARTS)if(!same(a,n))add(t,a,n);for(let i=0;i<NFM;i++)if(bit(want,FMAP,i)!==bit(now,FMAP,i))T.push(`FM station ${i+1}: in the list or not`);
 for(const r of ROWS){const n=span(r);if(n?!same(r[1],n):gbit(at(r),want)!==gbit(at(r),now))n?add(r[0],r[1],n):T.push(`${r[0]}: sent ${gbit(at(r),want)}, came back ${gbit(at(r),now)}`)}return T}
function plan(old){fmFix(img);const want=old.slice(),cp=(a,n)=>want.set(img.subarray(a,a+n),a),g=gm(old);
 for(let i=0;i<NCH;i++){const a=o(i);if(!hasCh(i)&&!isCh(old,i))continue;cp(a,16);cp(nm(i),8);if(hasCh(i)&&g!==gm()){const p=want[a+14]>>4&3;want[a+14]=want[a+14]&0xcf|(g?+(p>0):p?2:0)<<4}	// the powers have other numbers in GMRS mode
  for(const m of[USED,SCAN]){const k=1<<(i&7),b=m+(i>>3);want[b]=want[b]&~k|img[b]&k}}
 for(let i=0;i<NFM;i++)if(bit(img,FMAP,i)||bit(old,FMAP,i)){cp(FM+4*i,4);const k=1<<(i&7),b=FMAP+(i>>3);want[b]=want[b]&~k|img[b]&k}
 if(hasSet()){cp(KEY,6);for(const r of ROWS){const n=span(r);if(n)cp(r[1],n);else if(r[2]!=='power'||g===gm()){const[a,l,b]=at(r),k=(1<<b)-1<<l;want[a]=want[a]&~k|img[a]&k}}}
 return differs(want,old).length?[{name:'Channels and settings',size:END,write:(a,b)=>put(want,a,b),good:now=>!differs(want,now).length,tell:now=>differs(want,now)}]:[]}
/* ---------- firmware ---------- */
/* The maker's loader, 115200 baud. Published for the TD-H3, and in use on the TD-H8 with other programs. When the radio is switched on with the flashlight key held, it sends A5 again and
   again. It gets a greeting of 36 bytes, wipes 0 to 0xf7ff, and waits for block 0 for as long as it takes. A block is A1, or A2 for the last one, its number, a sum and 32 bytes. It answers
   A3 only for the block it expects, after it has written it and read it back; anything else stays without an answer and changes nothing. So a block can always go again. It never wipes itself */
const TOP=0xf800,GREET=[0xa0,0xee,0x74,0x71,0x07,0x74,...Array(30).fill(0x55)];
const block=(f,k,n)=>{const b=new Uint8Array(BL);b.set(f.subarray(k*BL,k*BL+BL));return[k===n-1?0xa2:0xa1,k>>8,k&255,sum(b),...b]};
const AGAIN='The radio may stay dark now, but it can be repaired: its loader is still there. Switch it off and install again. When the program wants to check the radio, choose “MIKA is on it, or it doesn’t start…”.';
async function flashIt(f,p){const n=Math.ceil(f.length/BL),t0=Date.now();if(f.length>TOP||f[0]!==2)throw new Err('This file can’t be installed. Nothing was changed.');
 await api('/open?baud=115200&port='+encodeURIComponent(p));let run=0;
 for(;;){if(stop)throw new Err('');if(Date.now()-t0>90000)throw new Err('The update mode didn’t answer. Nothing was changed.\n\nSwitch the radio off. Hold the flashlight key, not PTT, and switch it on. The plug has to be all the way in.');
  step('Waiting for the update mode. Hold the flashlight key and switch the radio on…',0);const r=await xf([],16,300);let k=0;while(k<r.length&&r[r.length-1-k]===0xa5)k++;run=k===r.length&&k?run+k:k;if(run>=8)break}
 // It has answered: from here on the old firmware is being wiped. More A5 means that the greeting got lost
 step('The radio is being wiped. Don’t touch the cable…',.02);let quiet=0,asked=0,sent=0;
 while(quiet<2){if(sent<8&&Date.now()-asked>400&&!quiet){await xf(GREET,0,1);asked=Date.now();sent++}const r=await xf([],64,350);quiet=r.length?0:quiet+1;if(sent>=8&&r.length)throw new Err('The radio didn’t take the greeting. Its firmware wasn’t changed. Switch it off and on and try again.')}
 let k=0,bad=0;
 while(k<n){if(!(k&31))step('Installing. Don’t touch the radio or the cable…',.03+.97*k/n);let next=-1;
  // Block 0 is lost as long as the radio is still wiping: it goes once a second. The others: the same one twice, then from three before to one after it, since only the answer may have been lost
  const T=k?10:14;for(let t=0;t<T&&next<0;t++){const from=k&&t>1?Math.max(1,k-3):k,to=k&&t>1?Math.min(n-1,k+1):k;for(let j=from;j<=to&&next<0;j++){const r=await xf(block(f,j,n),1,k?300:1000,true);if(r[0]===0xa3)next=j+1}}
  if(next<0){if(k===n-1)return false;throw new Err((k?`The radio stopped answering at block ${k+1} of ${n}. `:'The radio was wiped, but it doesn’t take the new firmware. ')+AGAIN)}
  if(next<=k&&++bad>20)throw new Err('Too much gets lost on the cable. '+AGAIN+' Use another cable, or plug it into the Mac itself.');k=next}
 return true}
const hex2=async d=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',d))].map(x=>x.toString(16).padStart(2,'0')).join('');
// Its maker's firmware is known by its checksum: this one was compared with seven versions that others made from it. Nothing else is taken, above all not the one for the other hardware
const TID={f0c51cfa9eba14e47d01527243ed147030c634db46c2cd224ba219583981e534:'230923'};
async function maker(d){if(d[0]===0x50&&d[1]===0x4b)throw new Err('This is the packed download. Double-click it in the Finder first. Then choose H8_230923.BIN, in the folder “1.Firmware Upgrade”.');const v=TID[await hex2(d)];
 if(!v)throw new Err('This isn’t TIDRADIO’s version 230923 for the TD-H8, or it is damaged. The right file is H8_230923.BIN, 61,521 bytes, from the folder “1.Firmware Upgrade” of the download. Versions that begin with 25 or 26 are for other hardware and must not go on this radio.');
 return{d,name:'TIDRADIO '+v,say:'This is TIDRADIO’s own firmware 230923 for the TD-H8 of the first and second generation, complete and unchanged. Channels, settings and the factory power settings stay.'}}
const finds=(d,t)=>{const b=[...t].map(c=>c.charCodeAt(0)).concat(0);for(let i=0;i<=d.length-b.length;i++)if(b.every((x,k)=>d[i+k]===x))return true;return false};
function trial(d){if(d.length<30000||d.length>TOP||d[0]!==2||!finds(d,'MIKA')||!finds(d,'TD-H8'))throw new Err('This isn’t a MIKA test version for the TD-H8, or it is damaged.');return{d,name:'MIKA test version'}}
const ends=(ok,t)=>ok?t:'Everything was sent, but the radio didn’t confirm the last block. Often only that answer is lost.\n\n'+t+'\n\nIf it doesn’t start: '+AGAIN;
const UPD='1. Leave the cable in. Switch the radio off.\n2. Choose Continue.\n3. Only now hold the flashlight key, not PTT, and switch the radio on: it listens for about a second. Let go when the bar on this page moves. The screen of the radio may stay dark.\n\nThen don’t touch the radio or the cable until it says that it is finished.';
addRadio({id:'tdh8',name:'TIDRADIO TD-H8',short:'TD-H8',nch:NCH,nameLen:8,ext:'.img',accept:'.img,.bin',setWord:'',modes:[['FM','FM']],tabs:{'FM memory':fmradio,Settings:settings,Buttons:buttons},
 startText:'For the TD-H8 of the first and second generation, with the firmware it came with. Opens the .img files CHIRP saves for it. Files saved here open in CHIRP too.',
 startNote:'Switch the radio on normally and plug in the cable. No keys to hold.',fileHint:'A TD-H8 .img file starts at 7,944 bytes. Files of a TD-H3, or of a TD-H8 of the third generation, can’t be opened here: their memory is laid out in another way.',
 how:'Switch the radio on normally, turn the volume up and push the plug all the way in. No keys to hold. Choose a frequency on which nobody is talking.',after:'If the radio doesn’t start again by itself, switch it off and on.',
 blank:blankImg,parse,build,summary:()=>`${all(NCH,hasCh).length} channels.`,
 hasCh,getCh,setCh,delCh,swapCh,dupCh,sets:()=>[],names:()=>['',''],byName(){},dmrRows:()=>[],
 side(c,up){return[el('fieldset',{},...field('Busy lock',el('input',{type:'checkbox',checked:!!c.busy,onchange(e){c.busy=e.target.checked;up()}})),...field('PTT ID',sl(c.pid||0,PID,v=>{c.pid=+v;up()})))]},
 notes(c){const n=[],t=c.perm===1?0:c.tx,k=mode(img);if(!can(c.rx)||t&&!can(t))n.push('The radio covers 136 to 174 and 400 to 520 MHz.');
  if(k===2&&t&&!(t>=14400000&&t<=14900000||t>=42000000&&t<=45100000))n.push('The radio is in its amateur radio mode: it doesn’t transmit here.');if(k===1&&c.mid)n.push('The radio is in its GMRS mode, which has no Medium: this becomes High.');
  if(t>46755000&&t<46772500&&t%2500===1250)n.push('GMRS 8 to 14 allows half a watt and narrow only. Whether the maker’s firmware sees to that isn’t confirmed, and Low is more by its maker’s numbers: 1 W.');return n},
 fit(c){if(c.mode!=='FM')return c.mode+', which this radio can’t do';if(!can(c.rx)||c.perm!==1&&c.tx&&!can(c.tx))return'outside this radio’s range';return{...c,...(gm()&&c.mid?{high:true,mid:false}:{})}},
 picker:()=>({el:null,say:'Names have 8 letters. The radio has no zones.',done(){}}),
 problems:()=>gm()&&all(30,hasCh).length?['The radio was in its GMRS mode when this was read. By CHIRP, channels 1 to 30 have fixed frequencies there, so the radio may put them back.']:[],askWrite:async()=>'all',who,hello,bye,readAll,plan,
 memory:{size:ROM,unit:BL,read:whole,complete:cal,more,why:'Do this once for each TD-H8, before you change anything, and give each file the name of its radio. It should hold the factory power settings, which are different on every radio. CHIRP’s files don’t have them. The program checks whether they came along, and says so.',say:'This reads the whole memory: channels, settings, and the factory power settings if the radio hands them over. The firmware isn’t in it: the radio doesn’t give it away.'},
 noFw:'MIKA for this radio is being made. So far there is only a test version, above. Don’t install its maker’s versions of 2025 or later (25xxxx, 26xxxx) on a radio with version 230923: they are for other hardware.',
 mute:'Is the MIKA test version on the radio? Then it can’t answer here, and that is normal. Choose “MIKA is on it, or it doesn’t start…”.',
 mk:{by:'TIDRADIO',read:maker,write:async(f,p)=>ends(await flashIt(f.d,p),'TIDRADIO’s firmware 230923 is on the radio, and it starts by itself. If it doesn’t, switch it off and on.'),how:UPD,dark:UPD,
  about:['This puts the firmware that TIDRADIO made back on the radio: to go back from MIKA, or to repair it. It needs the file H8_230923.BIN. TIDRADIO doesn’t offer it any more, so keep your copy. This program has none, because the file belongs to TIDRADIO.','The program takes only this one file, unchanged. It never touches channels, settings or the factory power settings: they are in another chip.','Confirmed on a real radio: it went back from the MIKA test version.'],
  steps:['Charge the battery. If you have the packed download, double-click it first: the file is in the folder “1.Firmware Upgrade”. Don’t start any of the programs in there.','Choose the file. The program checks it, then the radio. If MIKA is on the radio, it can’t answer that check: choose “MIKA is on it, or it doesn’t start…”.','When it says so, hold the flashlight key, not PTT, while you switch the radio on.'],
  back:'The part of the radio that takes the update is never overwritten. If an update breaks off, the radio may stay dark, but the same steps can be done again, as often as needed. When the program wants to check the radio, choose “MIKA is on it, or it doesn’t start…”.'},
 lab:{id:'tdh8test',read:trial,write:async(f,p)=>ends(await flashIt(f.d,p),'MIKA is on the radio, and it starts by itself. If it doesn’t, switch it off and on.\n\nTo go back: step 3 on this page, with H8_230923.BIN.'),how:UPD,dark:UPD,title:'4. Try the MIKA test version',button:'Get the newest test version…',
  first:'There is no full backup of a TD-H8 on this Mac. The factory power settings are in it, and MIKA will need them later. Make it with step 1 while the radio still has TIDRADIO’s firmware.',say:'It replaces TIDRADIO’s firmware on the radio. Go on only if you have H8_230923.BIN to go back.\n\nNext the program checks the radio, switched on normally.',
  about:['MIKA for this radio is only beginning. The test version receives only: there is nothing in it that could transmit. It shows whether MIKA runs on this hardware.','It takes the place of TIDRADIO’s firmware until you put that back with step 3. So have the file H8_230923.BIN ready first. Channels and the factory power settings stay as they are.','It passed its tests in an emulator, and the way it is installed was tried with a simulated radio. On a real one it was installed, receives, and was taken off again.']},
 help:[['Changing channels on a TD-H8','Switch the radio on normally, then Read radio, edit, Write radio. The radio starts again before and after it is written. That is normal. Leave the cable in until the program says that it is done. If it asks you to switch the radio off and on, do that and choose Continue.','The radio has 199 channels and no zones. A channel can be in the scan or not.','It has three modes, chosen on the radio: open, amateur radio and GMRS. The program shows which one it was in and never changes it. In GMRS mode there are only High and Low, and channels 1 to 30 have fixed frequencies.','Its powers are 1, 4 and 8 W by CHIRP’s list. They weren’t measured here.'],
  ['The factory power settings','Each radio has its own, set in the factory. Never write those of one radio to another. Write radio doesn’t touch them. The full backup reads them if the radio hands them over, and says whether they came along.'],
  ['Which TD-H8 is it?','Radios of 2023 with version 230923 belong here. The third generation has a new processor board, another greeting on the cable and versions that begin with 25; the program recognizes it and leaves it alone.'],
  ['Files','.img files are CHIRP’s: open them here, and open files saved here in CHIRP as TIDRADIO TD-H8, TD-H8-HAM or TD-H8-GMRS. The full backup from the Firmware page opens here as well.']],
});
})();
