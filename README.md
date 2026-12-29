<img src="images/icon.png" width="128" alt="KITSUNE">

# KITSUNE CPS 3.0

A free, open-source Mac program for fifteen radios. It edits channels and settings, backs up and installs firmware on the **RT-4D**, the
**RT-890**, the **RT-752** and the **KSUN UV60D**. It also edits the channels and settings of the **Baofeng UV-13 Pro V2** and **UV-5RX3**, the
**Radtel RT-470X** and **RT-900 BT**, the **Wouxun KG-UV9PX+** and **KG-UV980P**, the **TIDRADIO TD-H8**, **TD-M8S** and **TD-V2**, the **Explorer QRZ-1** and the **Yaesu FT5DR**, which keep
their maker's firmware. On the RT-900 BT it can also put Radtel's own firmware back.

**This is a personal project.** Anyone is welcome to use the program and the custom firmware, at their own risk. I only add radios that I own.

Independent and unofficial: not made or endorsed by Radtel, Baofeng, Wouxun, TIDRADIO, Explorer, GigaParts, TYT, Yaesu, RadioFoundry or REFW.

> **The program and its Update button are in use on a real Mac, with real radios. Our firmware runs on one or two real radios of each kind; new versions
> are tried in emulators first, and not everything has been tried on the air yet.** Use at your own risk and make the full backup first.

![The Channels page of KITSUNE CPS](images/cps.png)

## Highlights

- **Every setting and every button of the radio**, with the same names, groups and order for the four with our firmware
- The **UV-13 Pro V2** and the **RT-900 BT** too, with their maker's firmware: channels and settings, and the side keys of the RT-900 BT, but not
  their FM stations. Reading and writing are confirmed on a real one of each
- **RT-900 BT: puts Radtel's own firmware back on the radio**, from Radtel's file, and repairs it when an update broke off. The whole way is confirmed on a real
  radio that had this version already, so nothing had to be written. Writing another version was tried with Radtel's own update programs on a computer
- The **KG-UV9PX+** with its maker's firmware: channels and all settings, its 20 FM stations, side keys, scan groups, call list and VFO.
  Reading, writing, the full backup and SHTF 200 as a scan group are confirmed on a real one
- The **KG-UV980P**, a mobile radio for 10 m, 6 m, 2 m and 70 cm, the same way: channels and all settings, 20 FM stations, keys, scan groups and VFO.
  On both Wouxun radios, a list such as SHTF 200 can become a scan group of its own.
  Reading, writing and the backup are confirmed on a real one
- The **RT-470X** with its maker's firmware: its 256 channels, settings, three keys, DTMF codes and IDs. It says whether the radio has the old or the new circuit board.
  Tried with a simulated radio, not on a real one yet
- The **UV-5RX3** for 2 m, 1.25 m and 70 cm, with its maker's firmware: channels, all settings, DTMF codes, band limits and VFO.
  Reading and writing are confirmed on a real one, and it transmits on all three bands
- The **TD-H8**, first and second generation, with its maker's firmware: its 199 channels, 25 FM stations, settings, three keys and DTMF codes. The full backup
  checks whether the factory power settings of the radio came along. Reading, writing and the full backup are confirmed on a real one. It can also put a first, receive-only test version of MIKA on it, and
  TIDRADIO's own firmware back. The test version runs on a real radio; going back was tried with a simulated one only
- The **TD-M8S** with its maker's firmware: its 22 channels, all settings and its side key.
  Reading and writing are confirmed on a real one
- The **TD-V2** with its maker's firmware: its 16 channels, all settings and its side key.
  Reading, writing and the full backup are confirmed on a real one
- The **QRZ-1** with its maker's firmware: its 200 channels, settings, 24 FM stations and VFO, and files from RT Systems.
  Reading, writing with the check after it, and the full backup are confirmed on a real one with firmware BS1.66
- The **FT5DR** through its SD card: channels, banks, home channels, scan limits, APRS, WIRES-X and most settings.
  Reading and writing are confirmed with the card of a real one
- Channels, zones with names, the zone the radio starts in, 40 FM stations with names, and for DMR the talkgroups and contacts
- **Add channels:** ready-made lists from GMRS to satellites, SHTF 200 for a disaster (all of it or the top 20, also as a PDF to print), and repeaters and services near you from RepeaterBook and RadioReference
- **CSV files** for channels, also from CHIRP, and for FM stations, to take a list from one radio to the others
- **Recordings from the RT-752:** listen to the calls it has recorded, and save them as sound files
- **Backups… at the top:** every write saves what was on the radio first, and one click brings it back
- **Full backup and firmware install**, with the steps for the radio you chose, and the date of the last full backup. Before it installs, it asks the radio which one it is, and
  stops when it is another one. A firmware file from elsewhere is compared with every version we published
- **Newer firmware for each radio** shows as soon as you choose the radio, with the version it has now, and installs with one button. The program has its own Update button
- **Call Sign Lookup** for hams, from the free callbook HamDB.org
- **FCC rules and Band plan:** what changed for hams and GMRS and when it starts, and where your license lets you transmit
- All DMR users from RadioID.net, packed so that every one fits into the RT-4D
- Everything stays on your Mac

## New in CPS 3.0

- **New radio: Radtel RT-470X**, the 5 W model, with the firmware it came with: 256 channels, its settings, top key and side keys, DTMF codes, IDs with names, CSV files, a backup before every
  write, and the full backup
- **RT-470X:** works with the old and the new circuit board, and says after reading which one the radio has. That matters for Radtel's firmware files: the wrong one can stop the radio for good
- **RT-470X:** opens and saves the .img files of CHIRP
- **RT-470X:** an RT-470 with 10 W is left alone. A radio with a firmware the program doesn't know can be read, but isn't written
- **RT-470X:** its FM stations and the frequencies of its VFO can't be changed here, because how the radio keeps them isn't known well enough
- The RT-470X was tried with a simulated radio and against CHIRP's own driver, **not on a real one yet**

All versions are in [CHANGELOG.md](CHANGELOG.md).

## Download

| File | For |
|---|---|
| [KITSUNE-CPS-3.0.dmg](downloads/KITSUNE-CPS-3.0.dmg) | The program. Contains the firmware files for four radios |
| [KITSUNE-CPS-3.0-mac.zip](downloads/KITSUNE-CPS-3.0-mac.zip) | The same, if the .dmg won't open |

On a file's page, use the download button at the top right. Checksums are in `SHA256SUMS`.
The firmware files alone are on the pages of the radios: see [The radios](#the-radios).

## Install

### Install the program

1. Open the .dmg and drag **KITSUNE CPS** onto **Applications**.
2. Open it. macOS stops it the first time, because it isn't signed with a paid Apple developer account: choose **Done**,
   open **System Settings > Privacy & Security**, and choose **Open Anyway**.
3. It opens in your usual browser. Everything stays on your Mac.
4. Choose your radio in the menu at the top left.
5. Later versions: use the **Update** button at the top. It brings the program, and macOS doesn't ask again. Checking for updates asks this GitHub page for two small files; nothing about you or your radios is sent.
   Call Sign Lookup sends the call sign you enter to HamDB.org.
   The DMR user list comes from RadioID.net, only when you ask for it.

### Back up and install firmware

Open the **Firmware** tab of your radio:

1. **Back up** the whole radio, once.
2. **Check for newer firmware** gets the newest file for this radio. The radio isn't changed by that.
3. **Check radio**: with the radio switched on normally, the program asks it which one it is. Nothing is written.
4. **Install**, with the steps on the page. Without a check it asks the radio first, and when it is another one, nothing is installed. A radio
   that doesn't start any more can't be asked: for that there is **The radio doesn't start**, and you go by its label. If
   it is in its update mode already, **An update broke off** does the same.

**RT-4D:** if the first start says "Memory in use", another firmware has left data in the area KITSUNE needs. Make the full backup if you haven't
yet, then hold 1 to clear it. EXIT starts without it, and then nothing is saved.

| | RT-4D | RT-890 | RT-752 | UV60D |
|---|---|---|---|---|
| Update mode | Hold PTT while switching on | Hold PTT while switching on | Hold PTT while switching on | Hold PTT while switching on with the cable unplugged, then plug it in |
| The first time, and after an update that broke off | The same | Hold both side keys while switching on | First time: just switch on. Broken off: hold PTT and both side keys while switching on | The same |
| Screen in the update mode | Dark or blank: the maker's loader runs | FIRMWARE UPDATE. After an update that broke off: dark | FIRMWARE UPDATE, then dark while the maker's loader writes | Dark: the maker's loader runs |
| Screen while reading and writing channels | PC LINK | PC LINK | PC LINK | PC LINK |
| Lamp during the update | Up to the maker's loader | Flashes | Up to the maker's loader | On: the maker's loader |
| Reading and writing channels | Switch on normally. KITSUNE v1.5 and older: hold DOWN while switching on | Switch on normally | Switch on normally | Switch on normally |

The UV-13 Pro V2, the UV-5RX3, the RT-470X, the RT-900 BT, the KG-UV9PX+, the KG-UV980P, the TD-H8, the TD-M8S, the TD-V2, the QRZ-1 and the FT5DR aren't in the table: there is no firmware of ours for them. For
their channels, switch them on normally. Three of them have something of their own:

**RT-900 BT:** the page can put Radtel's own firmware back. Choose Radtel's file; the program checks it, and then the radio, switched on normally. When it says so, pull the plug
out of the radio and switch it off. Hold both keys under PTT, the orange one and the one below it, and switch it on until the screen shows UPDATE… Then push the plug in and choose Continue.
It takes half a minute if the radio has this version already, and about three minutes if not. If it breaks off, the screen stays empty when the radio is switched on: choose the file
again and **The radio doesn't start**. Charge the battery first: a power failure in one thousandth of a second near the end is the only thing the cable can't repair.

A MIKA **test program** gets into this radio the same way, but it runs from the memory only and replaces nothing. Choose **Get the newest test program…**, and the page says what to do. The first one
works on a real radio; [MIKA-RT-900-BT](https://github.com/DarthShibas/MIKA-RT-900-BT) says what the newest one tries.

**TD-H8:** the update mode is the flashlight key held while switching the radio on, not PTT, because PTT shares its line with the cable. The page can install the MIKA test version and put TIDRADIO's
firmware back, from H8_230923.BIN. If it breaks off, or MIKA is on the radio, choose **MIKA is on it, or it doesn't start** when the program wants to check the radio. Both are confirmed on a real radio. MIKA there has the buttons of the table below since its version 0.2, except for power and VOX: it only receives.

**FT5DR:** hold F MENU, touch SD CARD, choose 1 BACKUP and Write to SD. Put the card into the Mac, choose Read SD card, edit, and Write SD card. Back in the
radio, the same menu has Read from SD. The first time, macOS asks whether KITSUNE CPS SD Card
may use files on a removable volume: choose Allow. That is a small app that comes with the program and opens only this one file.

PTT is the rule for new versions and new radios too, and so is the lamp: it flashes green while a computer reads, red while it writes, and
during an update wherever our firmware does the update itself.

## Buttons and settings

Every MIKA and KITSUNE firmware comes with the same buttons and settings. This is the rule for new versions and new radios too. The
Buttons page of the CPS changes them. The KG-UV9PX+ keeps its maker's buttons; there the page changes PF1 pressed, PF2 held and PF3 held, and on
the KG-UV980P the keys A, B, C and PF1. On the TD-H8 it changes the top key and both side keys, pressed and held, and on the RT-470X the top key pressed and both side keys pressed and held. The TD-M8S and the
TD-V2 have one side key: monitor, power, alarm or nothing. The buttons of the UV-5RX3, the QRZ-1 and the FT5DR stay as they are.

| Button | Press | Hold |
|---|---|---|
| Side key 1, upper | Power | Spectrum |
| Side key 2, lower | Weather | Monitor |
| EXIT | Back; on the main screen, switch between A and B | |
| `*` | Scan | Lock the keys, or the key that has the lock printed on it: `#` on the RT-890 and UV60D, where held `*` opens the zones |
| `#` | Channels or VFO; in FM broadcast, station list or frequency | |
| 0 | Digit | FM broadcast |
| 1 | Digit | Scan |
| 2, 3 | Digit | Switch A/B; channels or VFO |
| 4, 5, 6 | Digit | Copy frequency (RT-4D: channel to VFO); weather; power |
| 7, 8 | Digit | VOX (RT-4D, which can't: FM or DMR in the VFO); reverse |
| 9 | Digit | UV60D call channel, RT-752 last heard, RT-4D call back, RT-890 Night Red |

| Setting | As it comes |
|---|---|
| Transmit time limit, light | 3 minutes, 30 seconds |
| Dual watch, key beep, quiet tail, battery saver | On, where the radio has them |
| Startup beep, key beep, voice prompts | A switch for each. RT-890: all three. RT-752 and UV60D: both beeps, no voice. RT-4D: makes none of them yet |
| Scan | Goes on when the signal ends. The lamp flashes meanwhile; "Scan lamp" switches that off. RT-890: "Standby lamp" for the flash in standby |
| VOX, roger beep, weather alert, automatic key lock | Off |
| Contrast | RT-4D: 4 of 15, lower if gray dots show in the background, higher if the letters are pale. The UV60D has it too |
| FM broadcast | 40 stations with names, 87.5 to 108 MHz. RDS on the RT-752; the FM chips of the other three have none |

## Transmit power

Every MIKA and KITSUNE firmware has the same three, and no others: **Low** 1 W, **Medium** half of High, **High** all
the radio has. This is the rule for new versions and new radios too.

| 2 m / 70 cm | Low | Medium | High |
|---|---|---|---|
| RT-752 | **1.1 / 1.17 W** | **6.95 / 6.65 W** | **12.5 / 10.92 W** |
| RT-890 | **1.1 / 1.1 W** | **2.5 / 1.88 W** | **4.5 / 3.7 W** |
| UV60D | **1.08 / 1.01 W** | 2.4 / 2.1 W | **4.85 / 4.2 W** |
| RT-4D, FM | **0.86 / 1.05 W** | **3.0 / 1.88 W** | **5.8 / 3.6 W** |

Bold: measured on one radio. The others are calculated. Two exceptions: DMR on the RT-4D has only Low and High,
because its DMR module knows only these: 1.65 and 5.4 W, measured on one radio. GMRS channels 8 to 14 always get half a watt at most, narrow (FCC 95.1767).

The FT5DR keeps its maker's four powers. The program uses three of them: Low 1 W (its L2), Medium 2.5 W (L3) and High 5 W, as Yaesu gives them.
The QRZ-1 keeps its maker's powers: 1, 2 and 5 W by its manual.
The TD-H8 keeps its maker's powers: 1, 4 and 8 W by CHIRP's list, not measured. In its GMRS mode it has High and Low only.
The RT-470X keeps its maker's powers: 2, 4 and 5 W by CHIRP's list, not measured.
The TD-V2 has High and Low only: 2 W and half a watt, by its maker's guide.
The UV-5RX3 has High and Low only. Measured on one radio: **3.9 and 0.72 W** on 2 m, **5.08 and 0.73 W** on 70 cm, and **5.5 W** on 1.25 m, on Low as well as on High. The program stores Low there as
on the other bands, so this comes from the radio. Its manual says 5 W on 2 m, 4 W on the other two, and 1 W on Low.
The KG-UV980P keeps its maker's powers. Its Medium is 20 or 10 W, on the Settings page.

The powers of our firmware are fixed, there is nothing to set. Radios of one kind differ, though: a second RT-4D made 2.9 W on 2 m on Low and
0.86 W on 70 cm. With a watt meter and a dummy load you can correct Low there: Menu > Radio Test, hold PTT, Up or Down, and MENU saves it.

## When it transmits

- GMRS channels 8 to 14 always narrow and with half a watt at most. On the RT-4D next to nothing goes out: its
  amplifier starts all at once there, with 1 W or more
- The RT-4D transmits on 136 to 174 and 420 to 480 MHz only
- The program sets channels outside the US amateur bands and GMRS to receive only when it adds them. You can change that for each channel
- Channels with an encryption key are receive only
- The FT5DR transmits on 144 to 148 and 430 to 450 MHz, and can't lock a channel there against transmitting
- The QRZ-1 transmits on 144 to 148 and 420 to 450 MHz as sold. If it was unlocked with the code of its seller, it transmits on 136 to 174 and 400 to 480 MHz.
  The program reads which it is, and never changes it
- The UV-13 Pro V2, the UV-5RX3, the RT-470X, the RT-900 BT, the KG-UV9PX+, the KG-UV980P, the TD-H8, the TD-M8S, the TD-V2 and the QRZ-1 do what their maker's firmware does, so there GMRS 8 to 14 isn't limited to
  half a watt

Transmit only where you are licensed to.

## What it can't do

- It runs on Macs only
- It installs our firmware on four radios. The other eleven keep their maker's firmware, and only their channels and settings can be changed. On the RT-900 BT and the TD-H8 the maker's
  firmware can be put back as well. What each firmware can't do is on its own page
- Channels for P25, D-STAR, NXDN and other digital modes: none of these radios has them. DMR is on the RT-4D, C4FM on the FT5DR
- RepeaterBook and RadioReference can be searched from the program only after those sites have approved it. Until then it opens the CSV files you download there
- It can't tell whether firmware from elsewhere is safe, only whether a file is one of ours, unchanged

## Build

- `cps/build.sh` makes the .dmg and `cps/release.py` a whole new version, with Python 3 only. The program is one page, `cps/index.html`, a file for each radio in `cps/radios/`, and a
  small helper in Perl, `cps/server.pl`, which every Mac has.
- The tests are described in [cps/tests/README.txt](cps/tests/README.txt).
- To add a radio to the program, see [cps/radios/README.txt](cps/radios/README.txt).
- `tools/check_page.py` checks that this page belongs to the current version.

## The radios

| Radio | Firmware |
|---|---|
| Radtel RT-752 | [MIKA-RT-752](https://github.com/DarthShibas/MIKA-RT-752) |
| Radtel RT-890 | [MIKA-RT-890](https://github.com/DarthShibas/MIKA-RT-890) |
| Radtel RT-4D | [KITSUNE-RT-4D](https://github.com/DarthShibas/KITSUNE-RT-4D) |
| KSUN UV60D (Quansheng UV-K5) | [KITSUNE-UV-60D](https://github.com/DarthShibas/KITSUNE-UV-60D) |
| Baofeng UV-13 Pro V2 (board UV13S) | None, its maker's firmware stays. Channels and settings in KITSUNE CPS |
| Baofeng UV-5RX3, with 1.25 m | None: it can't be updated. Channels and all settings in KITSUNE CPS |
| Radtel RT-900 BT | None so far, its maker's firmware stays, and can be put back. Channels, settings and side keys in KITSUNE CPS. [MIKA-RT-900-BT](https://github.com/DarthShibas/MIKA-RT-900-BT) |
| Radtel RT-470X | None so far, its maker's firmware stays. Channels, settings, keys and DTMF codes in KITSUNE CPS. [MIKA-RT-470X](https://github.com/DarthShibas/MIKA-RT-470X) |
| Wouxun KG-UV9PX+ | None, its maker's firmware stays. Channels and all settings in KITSUNE CPS |
| Wouxun KG-UV980P, a mobile radio | None, its maker's firmware stays. Channels and all settings in KITSUNE CPS |
| TIDRADIO TD-H8, first and second generation | So far a test version that receives only. Its maker's firmware can be put back. Channels, settings, FM stations and keys in KITSUNE CPS. [MIKA-TD-H8](https://github.com/DarthShibas/MIKA-TD-H8) |
| TIDRADIO TD-M8S | None, its maker's firmware stays. Channels, all settings and the side key in KITSUNE CPS |
| TIDRADIO TD-V2 | None, its maker's firmware stays. Channels, all settings and the side key in KITSUNE CPS |
| Explorer QRZ-1 | None, its maker's firmware stays. Channels, settings, FM stations and VFO in KITSUNE CPS |
| Yaesu FT5DR | None, its maker's firmware stays. Channels, banks, APRS and most settings in KITSUNE CPS, through its SD card |
| MIKA ATS25X1, a receiver | [MIKA-ATS25X1](https://github.com/DarthShibas/MIKA-ATS25X1) |

## License

MIT, see [LICENSE](LICENSE). The firmware inside the program has its own licenses, in `cps/licenses/`: KITSUNE for the RT-4D is MIT, based on
[RadioFoundry](https://github.com/radiofoundry/radiofoundry), and MIKA and the UV60D's KITSUNE are under the Apache License 2.0. The test version of MIKA for the TD-H8 is MIT, with parts under the Apache License 2.0,
based on [td-h3-fw](https://github.com/limehawk/td-h3-fw) and its [TD-H8 port](https://github.com/EA5JQP/td-h3-fw). The places of the ZIP codes are from the U.S. Census Bureau. The weather transmitters are from the National Weather
Service, by way of the table in [watchpost](https://github.com/branden-thompson/watchpost).
