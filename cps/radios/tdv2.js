// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The KITSUNE Project
// TIDRADIO TD-V2 (TID TD-V2) with the firmware of its maker: 16 channels of 16 bytes from address 0x10, settings at 0x2b0 and 0x3c0, the layout of the
// BF-888. Seen in what its maker's program (CPS_F8_FRS 1.0, for the F8 and BF-V8 family) reads and writes. That program tunes the radio at 0x300 to 0x3bf: never
// written here. Its own Write puts ff from 0x380 on there, and the radio's name back to 0x3d0; this one leaves both alone.
// Everything else is in tdm8s.js, which comes before this file.
'use strict';
cable888({id:'tdv2',name:'TIDRADIO TD-V2',short:'TD-V2',nch:16,first:0x10,set2:0x3c0,cal:[0x300,0x3c0],
 // A new list has no settings, only the name at 0x3d0, which tells it from a TD-M8S's
 bare:(d,none,named)=>named(d)&&none(d,0,16)&&none(d,0x110,0x3d0-0x110),blank(d,name){d.set(name,0x3d0);return d},wait:'wait three seconds',
 start:'No switch: its maker’s program has none',keys:'',kin:'It may be another relative of the Baofeng BF-888.',
 startText:'For the 16-channel TD-V2 with the firmware it came with. Opens the .img files CHIRP saves for it as Baofeng BF-888.',
 fileHint:'A TD-V2 .img file starts at 992 bytes. Files of its maker’s program and of a TD-M8S can’t be opened here.',
 offFrs:'The radio is made for FRS, and its maker’s program doesn’t let you change a frequency. How well it works on others isn’t known.',
 help:[['Changing channels on a TD-V2','Switch the radio on normally, then Read radio, edit, Write radio.','While it writes, the program may ask you to switch the radio off and on, once or twice. Leave the cable in, wait three seconds, and choose Continue.','The radio keeps no names. The list calls a channel by its FRS number, or by its frequency.','It has two powers: High is 2 W and Low half a watt, by its maker’s guide. FRS 8 to 14 has to stay on Low.','The calibration is in the backup, but it is never written.'],
  ['Frequencies','Its maker’s program shows the frequencies but doesn’t let you change them, because the radio is made for FRS. This program lets you, from 400 to 480 MHz, as CHIRP does. Transmit only where you are licensed to.'],
  ['CHIRP and this radio','CHIRP opens it as Baofeng BF-888, as its maker’s guide says, and the files go both ways.','On the cable and in its memory it looks like a BF-888, so the program can’t tell the two apart, and calls both TD-V2. It does know a TD-M8S.'],
  ['Not in here','The password of its maker’s program: it protects nothing on the radio, only that program asks for it. This program leaves it as it is.']],
});
