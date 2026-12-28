#!/bin/bash
# The SD card on a real Mac: starts the program with a made-up card (a small FAT disk image) and asks it to list, read and write it. macOS checks the signature of the
# app that asks. mac_card.sh "KITSUNE CPS.app" NAME. Made for a rented test Mac: it leaves the app that asks in the user's Library.
# What this can't show is the question itself: a disk image isn't a removable volume for macOS
APP="$1"; N="$2"; KEY=0123456789abcdef0123456789abcdef; PORT=$((20000 + RANDOM % 20000)); T="$(mktemp -d)"; bad=0
S="$HOME/Library/Application Support/KITSUNE CPS"; H="$S/Card/KITSUNE CPS SD Card.app"
note() { echo "$1"; echo "::notice title=$N $(sw_vers -productVersion)::$(printf '%s' "$1" | head -c 3500 | sed -e 's/%/%25/g' | tr -d '\r' | awk '{printf "%s%%0A", $0}')"; }
ok() { if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "BAD  $1: $2"; bad=1; fi; }
hdiutil create -quiet -size 40m -fs MS-DOS -volname RADIO -o "$T/card.dmg" && hdiutil attach -quiet "$T/card.dmg"
mkdir -p /Volumes/RADIO/FT5D/BACKUP; perl -e 'print pack("C*", map { $_ * 7 % 251 } 1 .. 130496)' > /Volumes/RADIO/FT5D/BACKUP/BACKUP.dat
# On a test Mac everything may be allowed to the shell already, so the program is kept away from the card here, with the same error macOS gives. The app that asks
# is started by macOS itself, outside of this
KITSUNE_NO_OPEN=1 KITSUNE_KEY=$KEY KITSUNE_LPORT=$PORT sandbox-exec -p '(version 1)(allow default)(deny file* (subpath "/Volumes/RADIO"))' /bin/bash "$APP/Contents/MacOS/kitsune-cps" > "$T/srv" 2>&1 &
sleep 5; note "$(head -c 500 "$T/srv")"
ask() { curl -s --max-time 200 -o "$T/out" -w '%{http_code}' -X POST ${3:+--data-binary "@$3"} "http://127.0.0.1:$PORT/$1?k=$KEY&name=$2"; }
F=/Volumes/RADIO/FT5D/BACKUP/BACKUP.dat
L="$(ask cards)"; LIST="$(cat "$T/out")"; R="$(ask card $F)"; SAID="$(head -c 600 "$T/out" | LC_ALL=C tr -cd '\11\12\15\40-\176')"; cmp -s "$T/out" $F && SAME=yes || SAME=no
perl -e 'print pack("C*", map { $_ * 11 % 251 } 1 .. 130496)' > "$T/new"; W="$(ask cardput $F "$T/new")"; WS="$(cat "$T/out")"; cmp -s "$T/new" $F && PUT=yes || PUT=no
Q0=$SECONDS; R2="$(ask card $F)"; Q=$((SECONDS - Q0))
note "list $L $LIST | read $R same=$SAME | write $W same=$PUT $WS | again $R2 in ${Q}s"
[ "$SAME" = yes ] || note "said: $SAID"
if [ -d "$H" ]; then
	note "$(codesign --verify --deep --strict --verbose=4 "$H" 2>&1; codesign -dvvv --requirements - "$H" 2>&1; codesign --verify --verbose=4 -a x86_64 "$H" 2>&1; ls -lR "$H" | head -30; lipo -info "$H/Contents/MacOS/sdcard")"
	for a in x86_64 arm64; do codesign --verify --deep --strict -a $a "$H"; ok "macOS accepts the signature, $a" $? 0; done
fi
curl -s -X POST "http://127.0.0.1:$PORT/quit?k=$KEY" >/dev/null; hdiutil detach -quiet /Volumes/RADIO
ok "reads the card" "$SAME" yes; ok "writes it" "$PUT" yes; exit $bad
