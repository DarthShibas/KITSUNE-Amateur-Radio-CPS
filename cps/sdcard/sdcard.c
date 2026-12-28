// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The KITSUNE Project
// KITSUNE CPS SD Card: the small app that macOS asks about before a memory card is used.
//
// KITSUNE CPS itself is a script, run by the Perl of macOS. macOS doesn't ask on behalf of its own programs, it refuses, and a script can't be added in
// System Settings either. An app with a signature of its own gets the question, and macOS remembers the answer for exactly this signature. So this file is
// built once and stays as it is: with any change, the question comes again.
//
// It does one job and ends. It takes no path: the only file it touches on a card is FT5D/BACKUP/BACKUP.dat, and on the Mac only the folder Card beside the backups.
//   job      a number for this job, then list, read or write, then the name of the card, one line each
//   data     what was read, or what is to be written
//   answer   the same number, then a line "card NAME" or "denied NAME" for each card, or "ok", or "no STEP ERRNO"
#ifdef __APPLE__	// built without Apple's headers: only what is used, from libSystem
typedef unsigned long size_t;
typedef long ssize_t;
typedef long long off_t;
typedef struct DIR DIR;
struct dirent { unsigned long long ino, seekoff; unsigned short reclen, namlen; unsigned char d_type; char d_name[1024]; };
#if defined(__x86_64__)
#define I64(f) __asm("_" f "$INODE64")
#else
#define I64(f)
#endif
DIR *opendir(const char *) I64("opendir");
struct dirent *readdir(DIR *) I64("readdir");
struct statfs { unsigned bsize; int iosize; unsigned long long blocks, bfree, bavail, files, ffree; int fsid[2]; unsigned owner, type, flags, sub; char fs[16], on[1024], from[1024]; unsigned more[8]; };	// 2168 bytes
int statfs(const char *, struct statfs *) I64("statfs");
int closedir(DIR *), open(const char *, int, ...), close(int), rename(const char *, const char *), fcntl(int, int, ...), *__error(void);
ssize_t read(int, void *, size_t), write(int, const void *, size_t);
off_t lseek(int, off_t, int);
char *getenv(const char *), *strchr(const char *, int);
size_t strlen(const char *);
int strcmp(const char *, const char *), memcmp(const void *, const void *, size_t);
void *memcpy(void *, const void *, size_t);
#define errno (*__error())
enum { O_RDONLY = 0, O_WRONLY = 1, O_RDWR = 2, O_NOFOLLOW = 0x100, O_CREAT = 0x200, O_TRUNC = 0x400, O_NONBLOCK = 4, EINTR = 4, ENOENT = 2, EPERM = 1, EACCES = 13, EFBIG = 27, EINVAL = 22, EIO = 5, DT_LNK = 10 };
#define SYNC(f) (fcntl(f, 51 /* F_FULLFSYNC: down to the card */) == 0 || fcntl(f, 85 /* F_BARRIERFSYNC */) == 0 || fsync(f) == 0)
int fsync(int);
#define ROOT "/Volumes"
static int far(const char *p) { struct statfs s; return statfs(p, &s) == 0 && !(s.flags & 0x1000 /* MNT_LOCAL */); }	// a network drive: macOS would ask about it too
#else	// for the tests
#define _DEFAULT_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <unistd.h>
#define SYNC(f) (fsync(f) == 0)
#define ROOT getenv("KITSUNE_CARDS")
#define far(p) 0
#endif

enum { MAX = 5000000, PATH = 1500 };
static unsigned char buf[MAX + 1], chk[MAX + 1];
static char out[60000], home[PATH];
static size_t no;

static void say(const char *s) { size_t n = strlen(s); if (no + n < sizeof out) { memcpy(out + no, s, n); no += n; } }
static void num(int v) { char t[12]; int i = 11; t[11] = 0; if (v < 0) v = 0; do t[--i] = (char)('0' + v % 10); while (v /= 10); say(t + i); }
static void bad(const char *step, int e) { say("no "); say(step); say(" "); num(e); say("\n"); }

// a, b, c and d put together. 0 if it doesn't fit
static int join(char *p, const char *a, const char *b, const char *c, const char *d) {
	const char *s[4] = { a, b, c, d };
	size_t n = 0;
	for (int i = 0; i < 4; i++) { size_t l = strlen(s[i]); if (n + l >= PATH) return 0; memcpy(p + n, s[i], l); n += l; }
	p[n] = 0;
	return 1;
}
static ssize_t get(int f, unsigned char *b) {	// the whole file, up to MAX + 1. -1 with errno
	size_t n = 0;
	while (n < MAX + 1) { ssize_t k = read(f, b + n, MAX + 1 - n); if (k < 0) { if (errno == EINTR) continue; return -1; } if (!k) break; n += (size_t)k; }
	return (ssize_t)n;
}
static int put(int f, const unsigned char *b, size_t n) {
	while (n) { ssize_t k = write(f, b, n); if (k < 0) { if (errno == EINTR) continue; return 0; } if (!k) { errno = EIO; return 0; } b += k; n -= (size_t)k; }
	return 1;
}
static int file(const char *name, const unsigned char *b, size_t n) {	// in the folder Card
	char p[PATH];
	if (!join(p, home, name, "", "")) return 0;
	int f = open(p, O_WRONLY | O_CREAT | O_TRUNC | O_NOFOLLOW, 0600);
	if (f < 0) return 0;
	int ok = put(f, b, n), e = errno;
	if (close(f)) ok = 0; else errno = e;
	return ok;
}
static int plain(const char *v) { return *v && *v != '.' && !strchr(v, '/'); }
static int card(char *p, const char *v) { return plain(v) && join(p, ROOT, "/", v, "/FT5D/BACKUP/BACKUP.dat"); }

static void list(void) {
	DIR *d = opendir(ROOT);
	if (!d) { bad("list", errno); return; }
	for (struct dirent *e; (e = readdir(d));) {
		char p[PATH];
		if (e->d_type == DT_LNK || strchr(e->d_name, '\n') || !plain(e->d_name) || !join(p, ROOT, "/", e->d_name, "") || far(p) || !card(p, e->d_name)) continue;
		int f = open(p, O_RDONLY | O_NOFOLLOW | O_NONBLOCK);
		if (f < 0 && errno != EPERM && errno != EACCES) continue;
		say(f < 0 ? "denied " : "card "); say(e->d_name); say("\n");
		if (f >= 0) close(f);
	}
	closedir(d);
	say("ok\n");
}
static void fetch(const char *v) {
	char p[PATH];
	if (!card(p, v)) { bad("name", EINVAL); return; }
	int f = open(p, O_RDONLY | O_NOFOLLOW);
	if (f < 0) { bad("open", errno); return; }
	ssize_t n = get(f, buf);
	int e = errno;
	close(f);
	if (n < 0) bad("read", e);
	else if (n > MAX) bad("read", EFBIG);
	else if (!file("data", buf, (size_t)n)) bad("save", errno);
	else say("ok\n");
}
// Over the old file, in its place, and read back. A file of another size isn't the one that was read, so it is left alone
static void store(const char *v) {
	char p[PATH], q[PATH];
	if (!card(p, v) || !join(q, home, "data", "", "")) { bad("name", EINVAL); return; }
	int f = open(q, O_RDONLY | O_NOFOLLOW);
	if (f < 0) { bad("data", errno); return; }
	ssize_t n = get(f, buf);
	int e = errno;
	close(f);
	if (n <= 0 || n > MAX) { bad("data", n < 0 ? e : EFBIG); return; }
	if ((f = open(p, O_RDWR | O_NOFOLLOW)) < 0) { bad("open", errno); return; }
	if (lseek(f, 0, 2) != (off_t)n) { close(f); bad("size", 0); return; }
	if (lseek(f, 0, 0) || !put(f, buf, (size_t)n) || !SYNC(f)) { e = errno; close(f); bad("write", e); return; }
	if (close(f)) { bad("write", errno); return; }
	f = open(p, O_RDONLY | O_NOFOLLOW);
	ssize_t m = f < 0 ? -1 : get(f, chk);
	e = errno;
	if (f >= 0) close(f);
	if (m != n || memcmp(buf, chk, (size_t)n)) bad("check", m < 0 ? e : 0); else say("ok\n");
}

int main(void) {
	const char *h = getenv("HOME");
	char p[PATH], q[PATH], *id, *op, *v = (char *)"";
	if (!h || *h != '/' || !join(home, h, "/Library/Application Support/KITSUNE CPS/Card/", "", "") || !join(p, home, "job", "", "")) return 2;
	int f = open(p, O_RDONLY | O_NOFOLLOW);
	if (f < 0) return 3;	// started by hand: there is nothing to do
	static char job[1200];
	ssize_t n = read(f, job, sizeof job - 1);
	close(f);
	if (n <= 0) return 3;
	char *e = strchr(id = job, '\n');
	if (!e) return 3;
	*e = 0; op = e + 1;
	if (!(e = strchr(op, '\n'))) return 3;
	*e = 0;
	if ((e = strchr(e + 1, '\n'))) { *e = 0; v = op + strlen(op) + 1; }
	if (!*id || strlen(id) > 40) return 3;
	say(id); say("\n");
	if (!strcmp(op, "list")) list();
	else if (!strcmp(op, "read")) fetch(v);
	else if (!strcmp(op, "write")) store(v);
	else bad("job", 0);
	if (!file("answer.new", (unsigned char *)out, no) || !join(p, home, "answer.new", "", "") || !join(q, home, "answer", "", "")) return 4;
	return rename(p, q) ? 4 : 0;
}
