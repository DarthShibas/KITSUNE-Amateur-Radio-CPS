#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 The KITSUNE Project
"""Builds and signs the app "KITSUNE CPS SD Card" (sdcard.c says what it is for), on any computer with clang, lld and Python: no Mac needed.
The results are kept beside this file: sdcard (Apple silicon and Intel) and CodeResources. With Info.plist and AppIcon.icns they are the whole app;
server.pl puts it together. The signature is ad hoc, without an Apple account, so macOS knows the app by this very build.
DON'T BUILD IT AGAIN without need: with a new signature everybody is asked again. `build.py check` says whether the files here still belong together."""
import base64, hashlib, os, plistlib, struct, subprocess, sys, tempfile
os.chdir(os.path.dirname(os.path.abspath(__file__)))
rd = lambda p: open(p, "rb").read()
sha = lambda b: hashlib.sha256(b).digest()
ID = plistlib.loads(rd("Info.plist"))["CFBundleIdentifier"].encode()
ICON = "../AppIcon.icns"
SYMS = "___error _close _closedir _fcntl _fsync _getenv _lseek _memcmp _memcpy _open _opendir _read _readdir _rename _statfs _strchr _strcmp _strlen _write dyld_stub_binder"

def resources():  # what is in the app besides the program and Info.plist, and the rules every app has
    d = rd(ICON); n = "Resources/AppIcon.icns"; o = lambda w: {"optional": True, "weight": float(w)}; x = lambda w: {"omit": True, "weight": float(w)}
    return plistlib.dumps({"files": {n: hashlib.sha1(d).digest()}, "files2": {n: {"hash2": sha(d)}},
        "rules": {"^Resources/": True, r"^Resources/.*\.lproj/": o(1000), r"^Resources/.*\.lproj/locversion.plist$": x(1100), r"^Resources/Base\.lproj/": {"weight": 1010.0}, "^version.plist$": True},
        "rules2": {r".*\.dSYM($|/)": {"weight": 11.0}, r"^(.*/)?\.DS_Store$": x(2000), "^.*": True, r"^Info\.plist$": x(20), "^PkgInfo$": x(20), "^Resources/": {"weight": 20.0},
            r"^(Frameworks|SharedFrameworks|PlugIns|Plug-ins|XPCServices|Helpers|MacOS|Library/(Automator|Spotlight|LoginItems))/": {"nested": True, "weight": 10.0},
            r"^Resources/.*\.lproj/": o(1000), r"^Resources/.*\.lproj/locversion.plist$": x(1100), r"^Resources/Base\.lproj/": {"weight": 1010.0},
            r"^[^/]+$": {"nested": True, "weight": 10.0}, r"^embedded\.provisionprofile$": {"weight": 20.0}, r"^version\.plist$": {"weight": 20.0}}})

def signature(code, seg, info, res):
    """An ad hoc signature: the checksum of every 4096 bytes of the program, and of Info.plist (1), the requirements (2) and CodeResources (3)"""
    blob = lambda m, b: struct.pack(">II", m, 8 + len(b)) + b
    req = blob(0xfade0c01, struct.pack(">I", 0)); special = [sha(res), sha(req), sha(info)]
    pages = [sha(code[i:i + 4096]) for i in range(0, len(code), 4096)]; ident = ID + b"\0"; at = 88 + len(ident) + 32 * 3
    cd = struct.pack(">IIIIIIIBBBBIIIIQQQQ", 0x20400, 2, at, 88, 3, len(pages), len(code), 32, 2, 0, 12, 0, 0, 0, 0, 0, seg[0], seg[1], 1)
    cd = blob(0xfade0c02, cd + ident + b"".join(special) + b"".join(pages))
    parts = [(0, cd), (2, req), (0x10000, blob(0xfade0b01, b""))]; o = 12 + 8 * len(parts); index = b""
    for t, b in parts: index += struct.pack(">II", t, o); o += len(b)
    return blob(0xfade0cc0, struct.pack(">I", len(parts)) + index + b"".join(b for _, b in parts))

def commands(m):  # (kind, place) of every load command
    n, at = struct.unpack_from("<I", m, 16)[0], 32
    for _ in range(n): c, s = struct.unpack_from("<II", m, at); yield c, at; at += s

def sign(m, info, res):  # in place of the linker's own signature
    m = bytearray(m); at = {c: p for c, p in commands(m) if c != 0x19}; segs = {bytes(m[p + 8:p + 24]).rstrip(b"\0"): p for c, p in commands(m) if c == 0x19}
    cs, le, tx = at[0x1d], segs[b"__LINKEDIT"], segs[b"__TEXT"]; start = struct.unpack_from("<I", m, cs + 8)[0]; assert start % 16 == 0
    text = struct.unpack_from("<QQ", m, tx + 40); size = len(signature(bytes(start), text, info, res)); room = size + 15 & ~15
    off = struct.unpack_from("<Q", m, le + 40)[0]; page = 16384 if struct.unpack_from("<I", m, 4)[0] == 0x100000c else 4096; new = start + room - off
    struct.pack_into("<I", m, cs + 12, room); struct.pack_into("<Q", m, le + 32, new + page - 1 & ~(page - 1)); struct.pack_into("<Q", m, le + 48, new)
    code = bytes(m[:start]); return code + signature(code, text, info, res).ljust(room, b"\0")

def slices(f): return [(struct.unpack_from(">IIIII", f, 8 + 20 * i)) for i in range(struct.unpack_from(">I", f, 4)[0])]

def check():
    f, info, res = rd("sdcard"), rd("Info.plist"), rd("CodeResources"); assert res == resources(), "CodeResources"
    for cpu, _, at, n, _ in slices(f):
        m = f[at:at + n]; assert sign(m, info, res) == m, "signature"
    return hashlib.sha256(f).hexdigest()

if sys.argv[1:] == ["check"]: print("ok  ", check()); sys.exit()
info, res = rd("Info.plist"), resources()
with tempfile.TemporaryDirectory() as T:
    open(T + "/libSystem.tbd", "w").write("--- !tapi-tbd\ntbd-version: 4\ntargets: [ x86_64-macos, arm64-macos ]\ninstall-name: '/usr/lib/libSystem.B.dylib'\ncurrent-version: 1311\nexports:\n"
        "  - targets: [ x86_64-macos, arm64-macos ]\n    symbols: [ " + ", ".join(SYMS.split()) + " ]\n  - targets: [ x86_64-macos ]\n    symbols: [ '_opendir$INODE64', '_readdir$INODE64', '_statfs$INODE64' ]\n...\n")
    done = []
    for a, v, more in (("x86_64", "10.13", []), ("arm64", "11.0", ["-fixup_chains"])):
        subprocess.run(["clang", "-target", f"{a}-apple-macos{v}", "-Wall", "-Wextra", "-Os", "-fno-stack-protector", "-ffreestanding", "-fno-builtin", "-c", "sdcard.c", "-o", f"{T}/{a}.o"], check=True)
        subprocess.run(["ld64.lld-18", "-arch", a, "-platform_version", "macos", v, "14.0", "-adhoc_codesign", "-dead_strip", "-x", *more, "-o", f"{T}/{a}", f"{T}/{a}.o", T + "/libSystem.tbd"], check=True)
        done.append(sign(rd(f"{T}/{a}"), info, res))
fat, at, body = b"", 16384, b""
for m in done:
    cpu, sub = struct.unpack_from("<II", m, 4); fat += struct.pack(">IIIII", cpu, sub, at, len(m), 14); body = body.ljust(at - 16384, b"\0") + m; at += len(m) + 16383 & ~16383
out = (struct.pack(">II", 0xcafebabe, len(done)) + fat).ljust(16384, b"\0") + body
open("sdcard", "wb").write(out); open("CodeResources", "wb").write(res); os.chmod("sdcard", 0o755)
print("built", len(out), "bytes", check())
