// Modified by palmsnipe for Northline 0.4.28 on 2026-12-30. See NOTICE.txt and README.md.
/* log.c - the log. A line goes into memory and a thread takes it to the disk five times a second, so writing one costs no time
 * where it is written. Every run has a file of its own in data\out, and only the last ones are kept. Nothing private belongs into a line.
 * From SensusMirror. */
#include "benchmark.h"
#include "internal.h"

#define ROOM (512 * 1024u)
#define FILE_MOST (6u * 1024 * 1024)                   /* then only what matters, and nothing after twice that */
#define RUNS 9
#define HISTORY_BYTES (75u * 512 * 1024)   /* 3 × (12 MiB log + 512 KiB queue) */
static int retained;
#define LAST_RUN 9999
const core_app *core;
static wchar_t g_out[300];
static lock lk;
static char *mem;
static u32 put_at, got_at, lost, written;
static volatile u32 on_disk;                           /* up to where of put_at */
static wchar_t file[340];
static HANDLE out = INVALID_HANDLE_VALUE;
static int started, run;
static HANDLE wake;

void log_line(int level, const char *f, ...)
{
  char t[1100];
  u32 now = GetTickCount();
  va_list ap;
  if (!started) return;
  int n = fmt(t, sizeof t, "%5d.%03d %s ", now / 1000, now % 1000, level == LOG_ERROR ? "ERROR" : level == LOG_INFO ? "     " : "    .");
  va_start(ap, f);
  n += fmt_v(t + n, (int)sizeof t - n - 2, f, ap);
  va_end(ap);
  t[n] = 0;
  lock_in(&lk);
  if ((level != LOG_DETAIL || written < FILE_MOST) && written < 2 * FILE_MOST) {
    t[n++] = '\r'; t[n++] = '\n';
    if (ROOM - (put_at - got_at) < (u32)n) lost++;
    else for (int i = 0; i < n; i++) mem[(put_at + (u32)i) % ROOM] = t[i];
    if (ROOM - (put_at - got_at) >= (u32)n) put_at += (u32)n;
  }
  lock_out(&lk);
}

/* One writer. Keep the batch in the ring until the whole write is durable.
 * A short write resumes at its suffix. A flush retry writes no bytes.
 * On failure yield to the normal wake interval, including on a full disk. */
static int stalled;
static void to_disk(void)
{
  static char piece[16384 + 80];
  static u32 payload, size, sent;
  if (out == INVALID_HANDLE_VALUE) return;
  for (;;) {
    if (!size) {
      lock_in(&lk);
      payload = put_at - got_at;
      if (payload > 16384) payload = 16384;
      if (lost) {
        size = (u32)fmt(piece, 80, "ERROR [log] %u lines lost here: too many at once\r\n", lost);
        lost = 0;
      }
      for (u32 i = 0; i < payload; ++i) piece[size + i] = mem[(got_at + i) % ROOM];
      while (payload && piece[size + payload - 1] != '\n') --payload;
      lock_out(&lk);
      size += payload;
      if (!size) return;
    }
    if (sent < size) {
      DWORD put = 0;
      if (!WriteFile(out, piece + sent, size - sent, &put, 0) || put > size - sent) break;
      sent += put;
      if (sent != size) break;
    }
    if (!FlushFileBuffers(out)) break;
    lock_in(&lk);
    written += payload;
    got_at += payload;
    on_disk = got_at;
    lock_out(&lk);
    sent = size = 0;
    __atomic_store_n(&stalled, 0, __ATOMIC_RELEASE);
  }
  __atomic_store_n(&stalled, 1, __ATOMIC_RELEASE);
}

/* a crash: written straight to the file, as there may be no later. The addresses are counted from ihu_main, whose place is in the log. */
static LONG on_crash(void **info)
{
  static int count;
  static char t[900];
  const DWORD *r = info[0], *c = info[1];              /* EXCEPTION_RECORD; CONTEXT: flags, r0 to r12, sp, lr, pc, psr */
  DWORD put;
  if (count++ > 5 || out == INVALID_HANDLE_VALUE) return 0;
  int n = fmt(t, sizeof t, "\r\nERROR [crash] code %x at %x, address %x %x\r\n", r[0], r[3], r[4] ? r[5] : 0, r[4] > 1 ? r[6] : 0);
  for (int i = 1; i <= 17; i++) n += fmt(t + n, (int)sizeof t - n, "%s=%x ", i == 14 ? "sp" : i == 15 ? "lr" : i == 16 ? "pc" : i == 17 ? "psr" : i > 10 ? "r1+" : "r", c[i]);
  n += fmt(t + n, (int)sizeof t - n, "\r\nthis program's ihu_main is at %x; stack:", (u32)ihu_main);
  if (c[14] && !(c[14] & 3)) for (int i = 0; i < 24 && ((c[14] + 4u * (u32)i) & 0xFFF || !i); i++) n += fmt(t + n, (int)sizeof t - n, " %x", ((const DWORD *)c[14])[i]);
  n += fmt(t + n, (int)sizeof t - n, "\r\n");
  WriteFile(out, t, (DWORD)n, &put, 0);
  FlushFileBuffers(out);
  return 0;                                            /* EXCEPTION_CONTINUE_SEARCH */
}

static DWORD log_thread(void *unused)
{
  (void)unused;
  touch_stack(6);
  for (;; WaitForSingleObject(wake, 200)) { to_disk(); bench_flush(); }
  return 0;
}

/* palmsnipe, 2026-12-27. Opt in with a folder on a single numeric UH mount.
 * A new directory protects logs from previous sessions, even after reinstall. */
static int usb_state, write_error;
static unsigned report_generation;
int usb_result(void) { return __atomic_load_n(&usb_state, __ATOMIC_ACQUIRE); }
static void usb_status(int state) { __atomic_store_n(&usb_state, state, __ATOMIC_RELEASE); }

/* As in alew3/Core #30, avoid USB writes during a phone session. The
 * observer normally samples at least every 250 ms. Fail closed at startup,
 * on an unknown state or if it stops. Never block the observer on USB I/O. */
static unsigned idle_sample;
void usb_idle_sample(unsigned idle_at)
{
  __atomic_store_n(&idle_sample, idle_at, __ATOMIC_RELEASE);
  if (!idle_at && usb_result()) usb_status(0);
}
static int can_export(void)
{
  unsigned at = __atomic_load_n(&idle_sample, __ATOMIC_ACQUIRE);
  return at && GetTickCount() - at < 1000u;
}

static int to_stick(const wchar_t *folder, const wchar_t *from)
{
  static BYTE piece[16384];
  wchar_t path[340];
  DWORD n, put;
  wsprintfW(path, L"%s\\%s", folder, from + ihu_wcslen(g_out) + 1);
  HANDLE a = CreateFileW(from, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, 0, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, 0);
  if (a == INVALID_HANDLE_VALUE) return 0;
  int ok = 0;
  if (!can_export()) { CloseHandle(a); return 0; }
  HANDLE b = CreateFileW(path, GENERIC_WRITE, 0, 0, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0);
  if (b != INVALID_HANDLE_VALUE) {
    DWORD size = SetFilePointer(b, 0, 0, 2);
    DWORD target = GetFileSize(a, 0);
    if (target < 0x80000000u && size <= target && SetFilePointer(a, (LONG)size, 0, 0) == size) {
      while (size < target && can_export()) {
        DWORD left = target - size;
        if (!ReadFile(a, piece, left < sizeof piece ? left : sizeof piece, &n, 0) ||
            !n || !can_export() || !WriteFile(b, piece, n, &put, 0) || put != n) break;
        size += n;
      }
      ok = size == target && can_export() && FlushFileBuffers(b);
    }
    if (!CloseHandle(b)) ok = 0;
  }
  CloseHandle(a);
  return ok;
}

static int folder_exists(const wchar_t *path)
{
  DWORD a = GetFileAttributesW(path);
  return a != 0xFFFFFFFFu && (a & FILE_ATTRIBUTE_DIRECTORY);
}

static const wchar_t *const patterns[] = { L"view-0000.log", L"stats-0000.csv", L"brief-0000.txt" };
static void report_path(wchar_t *path, int kind, int index)
{
  wsprintfW(path, kind == 1 ? L"%s\\stats-%04d.csv" : L"%s\\brief-%04d.txt", g_out, index);
}

void report_line(int summary, const char *text)
{
  static const char header[] = "test,elapsed_ms,interval_ms,received,decoded,drawn,swaps,uploaded,shared,direct,dim,live,lent,map_decoded,cluster_draws,display,route,dim_rate\r\n";
  wchar_t path[340];
  if (usb_result() == 2) usb_status(3);
  report_path(path, summary ? 2 : 1, run);
  HANDLE h = CreateFileW(path, GENERIC_WRITE, FILE_SHARE_READ, 0, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0);
  DWORD n, len = (DWORD)strlen(text);
  if (h == INVALID_HANDLE_VALUE) { __atomic_store_n(&write_error, 1, __ATOMIC_RELEASE); LOGE("[benchmark] cannot open report, error %u", GetLastError()); return; }
  DWORD end = SetFilePointer(h, 0, 0, 2);
  int ok = end != 0xFFFFFFFFu;
  if (!summary && !end) ok = WriteFile(h, header, sizeof header - 1, &n, 0) && n == sizeof header - 1;
  if (!ok || !WriteFile(h, text, len, &n, 0) || n != len || !FlushFileBuffers(h)) {
    __atomic_store_n(&write_error, 1, __ATOMIC_RELEASE);
    LOGE("[benchmark] report write failed, error %u", GetLastError());
  }
  CloseHandle(h);
  __atomic_add_fetch(&report_generation, 1u, __ATOMIC_RELEASE);
}

static int copy_run(const wchar_t *folder, int index)
{
  wchar_t path[340];
  wsprintfW(path, L"%s\\view-%04d.log", g_out, index);
  int ok = (index != run && GetFileAttributesW(path) == 0xFFFFFFFFu) || to_stick(folder, path);
  for (int k = 1; k <= 2; ++k) {
    report_path(path, k, index);
    if (GetFileAttributesW(path) != 0xFFFFFFFFu && !to_stick(folder, path)) ok = 0;
  }
  return ok;
}

static int path_missing(const wchar_t *path)
{
  if (GetFileAttributesW(path) != 0xFFFFFFFFu) return 0;
  DWORD error = GetLastError();
  return error == 2 || error == 3;   /* file or path not found */
}

/* Once the snapshot is closed, check only for removal. Never reopen the
 * output on a log update, a second stick or a phone state change. Require
 * two missing-path readings, not a generic storage error, to rearm. */
static void wait_for_removal(const wchar_t *mount, const wchar_t *marker)
{
  int missing = 0;
  for (;;) {
    Sleep(1000);
    if (!can_export()) { missing = 0; usb_status(0); continue; }
    if (!usb_result()) usb_status(3);   /* the phone may have generated new logs */
    // A mount lookup can fail even when the marker is still readable.
    if (path_missing(mount) && path_missing(marker)) {
      if (++missing == 2) { usb_status(0); return; }
      continue;
    }
    missing = 0;
  }
}

static DWORD stick_thread(void *unused)
{
  static WIN32_FIND_DATAW r;
  static wchar_t folder[224], path[340], marker[200], mount[16];
  int previous = 1;
  (void)unused;
  touch_stack(4);
  for (;;) {
    Sleep(10000);
    if (!can_export()) { usb_status(0); continue; }
    int matches = 0;
    HANDLE h = FindFirstFileW(L"\\UH*", &r);
    if (h != INVALID_HANDLE_VALUE) {
      do {
        const wchar_t *name = r.cFileName;
        if (!(r.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) || name[0] != 'U' || name[1] != 'H') continue;
        int i = 2;
        while (name[i] >= '0' && name[i] <= '9') ++i;
        if (i < 3 || i > 10 || name[i]) continue;
        wsprintfW(marker, L"\\%s\\%s", name, core->stick_logs);
        if (folder_exists(marker)) {
          ++matches;
          wsprintfW(mount, L"\\%s", name);
          wsprintfW(path, L"%s", marker);
        }
      } while (FindNextFileW(h, &r));
      FindClose(h);
    }
    if (matches != 1) { usb_status(matches ? -2 : 0); folder[0] = 0; continue; }
    int k = 0;
    while (path[k] && path[k] == folder[k]) ++k;
    if (path[k] || folder[k] != '\\' || !folder_exists(folder)) {
      folder[0] = 0;
      for (int i = 1; i <= 999 && can_export(); ++i) {
        wsprintfW(marker, L"%s\\Run%03d", path, i);
        if (CreateDirectoryW(marker, 0)) {
          wsprintfW(folder, L"%s", marker);
          previous = 1;
          break;
        }
        if (!folder_exists(marker)) break;
      }
    }
    if (!can_export()) { usb_status(0); continue; }
    if (!folder[0]) { usb_status(-1); continue; }
    usb_status(1);
    /* A slow or full stick gets the most recent evidence first. */
    unsigned generation = __atomic_load_n(&report_generation, __ATOMIC_ACQUIRE);
    int ok = copy_run(folder, run);
    for (; previous <= retained && can_export(); ++previous) {
      int index = run - previous;
      if (!copy_run(folder, index > 0 ? index : index + LAST_RUN)) { ok = 0; break; }
    }
    if (!can_export()) usb_status(0);
    else if (!ok || __atomic_load_n(&write_error, __ATOMIC_ACQUIRE) ||
        __atomic_load_n(&stalled, __ATOMIC_ACQUIRE)) usb_status(-1);
    else if (!bench_pending() && generation == __atomic_load_n(&report_generation, __ATOMIC_ACQUIRE)) {
      usb_status(2);
      wait_for_removal(mount, path);
      folder[0] = 0;
    }
  }
}

static int number_of(const wchar_t *name)
{
  for (int kind = 0; kind < 3; ++kind) {
    int n = 0, start = kind ? 6 : 5;
    for (int i = 0; ; ++i) {
      if (i >= start && i < start + 4) {
        if (name[i] < '0' || name[i] > '9') break;
        n = n * 10 + name[i] - '0';
      } else if (name[i] != patterns[kind][i]) break;
      else if (!name[i]) return n;
    }
  }
  return -1;
}

static void log_start(void)
{
  WIN32_FIND_DATAW r;
  int last = 0, low = 0;
  u32 bytes[RUNS] = {0};
  retained = RUNS;
  lock_init(&lk);
  mem = ihu_alloc(ROOM);
  wsprintfW(g_out, L"%sout", core->data);
  CreateDirectoryW(g_out, 0);
  /* Locate the newest number, then count each session as a group.
   * Only an over-budget history needs another directory scan. */
  for (int pass = 0; pass < 3; pass++) {
    wsprintfW(file, L"%s\\*", g_out);
    HANDLE h = FindFirstFileW(file, &r);
    if (h == INVALID_HANDLE_VALUE) break;
    do {
      int n = number_of(r.cFileName);
      if (n <= 0 || (r.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)) continue;
      if (!pass) {
        if (n > last) last = n;
        if (n <= RUNS && n > low) low = n;
        continue;
      }
      int age = last - n;
      if (age < 0) age += LAST_RUN;
      if (age >= retained) {
        wsprintfW(file, L"%s\\%s", g_out, r.cFileName);
        DeleteFileW(file);
      } else if (pass == 1) {
        if (r.nFileSizeHigh || bytes[age] > HISTORY_BYTES ||
            r.nFileSizeLow > HISTORY_BYTES - bytes[age])
          bytes[age] = HISTORY_BYTES + 1;
        else bytes[age] += r.nFileSizeLow;
      }
    } while (FindNextFileW(h, &r));
    FindClose(h);
    // The high end coexists with 0001..0009 only during rollover.
    if (!pass && last == LAST_RUN && low) last = low;
    if (pass == 1) {
      u32 left = HISTORY_BYTES;
      for (int i = 0; i < RUNS; ++i) {
        if (bytes[i] > left) { retained = i; break; }
        left -= bytes[i];
      }
      if (retained == RUNS) break;
    }
  }
  run = last = last % LAST_RUN + 1;
  wsprintfW(file, L"%s\\view-%04d.log", g_out, last);
  out = CreateFileW(file, GENERIC_WRITE, FILE_SHARE_READ, 0, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0);
  started = mem != 0 && out != INVALID_HANDLE_VALUE;
  if (!started) __atomic_store_n(&write_error, 1, __ATOMIC_RELEASE);
  HANDLE unit = LoadLibraryW(L"coredll.dll");
  void *(*fast)(void *, const void *, size_t) = unit ? GetProcAddressW(unit, L"memcpy") : 0;
  void *(*handler)(DWORD, void *) = unit ? GetProcAddressW(unit, L"AddVectoredExceptionHandler") : 0;
  if (fast) copy_fast = fast;
  if (handler) handler(1, on_crash);
  WORD t[8] = { 0 };
  GetLocalTime(t);
  LOG("[log] run %d, %04d-%02d-%02d %02d:%02d:%02d by the unit's clock; the numbers in front are seconds since the unit started", last, t[0], t[1], t[3], t[4], t[5], t[6]);
}
void core_start(const core_app *app)
{
  core = app;
  log_start();
  wake = CreateEventW(0, 0, 0, 0);
  thread_start("log", log_thread, 0, 0, 251);
  if (app->stick_logs) thread_start("stick", stick_thread, 0, 0, 252);
}

void log_sync(void)
{
  u32 to = put_at, t = GetTickCount();
  if (wake) SetEvent(wake);
  while ((bench_pending() || ((int)(on_disk - to) < 0 && !__atomic_load_n(&stalled, __ATOMIC_ACQUIRE))) &&
         GetTickCount() - t < 1000) Sleep(2);
}

/* ---- small things that need the log ---- */
__attribute__((noinline)) void touch_stack(int pages)
{
  char page[3800];
  page[0] = page[3799] = (char)pages;
  __asm__ volatile("" : : "r"(page) : "memory");       /* or the compiler keeps only the two bytes */
  if (pages > 1) touch_stack(pages - 1);
  __asm__ volatile("" : : "r"(page) : "memory");       /* not a tail call */
}

void *(*copy_fast)(void *, const void *, size_t) = memcpy;

HANDLE thread_start(const char *name, DWORD (*fn)(void *), void *arg, DWORD stack, int priority)
{
  DWORD id = 0;
  HANDLE th = CreateThread(0, stack, fn, arg, stack ? 0x10000 /* STACK_SIZE_PARAM_IS_A_RESERVATION */ : 0, &id);
  if (!th) { LOGE("[thread] %s cannot be started, error %u", name, GetLastError()); return 0; }
  static int (*set)(HANDLE, int);
  if (!set) { HANDLE unit = LoadLibraryW(L"coredll.dll"); if (unit) set = GetProcAddressW(unit, L"CeSetThreadPriority"); }
  int ok = priority != 251 && set ? set(th, priority) : 1;
  LOGD("[thread] %s: %x, priority %d%s", name, id, priority, ok ? "" : " refused");
  return th;
}

HANDLE dll_load(const char *name)
{
  wchar_t w[80];
  int i = 0;
  for (; name[i] && i < 79; i++) w[i] = (wchar_t)name[i];
  w[i] = 0;
  HANDLE h = LoadLibraryW(w);
  if (h) LOGD("[dll] %s loaded", name); else LOGE("[dll] %s cannot be loaded, error %u", name, GetLastError());
  return h;
}

void *dll_function(HANDLE dll, const char *name)
{
  wchar_t w[220];
  int i = 0;
  if (!dll) return 0;
  for (; name[i] && i < 219; i++) w[i] = (wchar_t)name[i];
  w[i] = 0;
  void *p = GetProcAddressW(dll, w);
  if (!p) LOGE("[dll] there is no %s", name);
  return p;
}
