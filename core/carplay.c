// Modified by palmsnipe for Northline 0.4.38 on 2026-12-31. See NOTICE.txt.
/* carplay.c - the phone's CarPlay picture in full view, from the unit's own programs.
 *
 * The unit's DiPO.exe talks to the iPhone. It tells the phone how large the picture may be, puts the H.264 it gets into shared memory
 * (the "ring"), from where the unit's player takes it, and hands touches on. The menu tells it with one call what is on the screen.
 * So nothing of that is done again here. This
 *   1. writes a larger picture size (the unit has 748 x 480) to where DiPO.exe takes it from when an iPhone connects,
 *   2. makes the menu's call "CarPlay is on the screen" while the app is on the screen, so that the phone sends its picture,
 *   3. reads along in the ring, gives the pictures to a decoder of our own (video.c), and keeps large ones from the unit's player, and
 *   4. tells DiPO.exe where the picture is, and which finger is meant for it.
 * Everything is in memory: when the unit restarts, it is as it was. No file or setting of the unit is changed.
 *
 * All places and names below were read out of the programs of an IHU 3.2. Before anything is written, the code of the running DiPO.exe
 * is compared with those by a checksum; with one that is not in BUILDS, this does nothing. */
#include "benchmark.h"
#include "internal.h"
#include "h264.h"

volatile int carplay_lent, carplay_route, carplay_link, carplay_size, carplay_live, carplay_x, carplay_y, carplay_w, carplay_h;
static volatile int wanted, full, new_size, ending;      /* from the page. ending 1: the app is being closed, 2: all is put back */

/* ---- DiPO.exe's memory. It is always loaded at 0x10000 ---- */
enum { CODE = 0x1E000, CODE_BYTES = 0x1A000 };         /* the functions that were read */
typedef struct {
  u32 sum;                                             /* of the code */
  u32 status;                                          /* what the menu last said is on the screen, see SAID_ */
  u32 client;                                          /* -> +0x3C -> the settings, +0x60: width, height, both in mm, features, pictures a second.
                                                        * -> +0x2C -> what each iPhone is told, +0x10: pictures a second, ?, width, height, both in mm */
  u32 session;                                         /* 3, 4: an iPhone is connected with CarPlay */
  u32 ask_kind;                                        /* what to open on the phone; 0: what was open last */
  u32 screen;                                          /* -> +0x1C: whose the screen is, see OWNER_ */
  u32 input;                                           /* -> +8: the touch thread; +0xC: x, y, w, h of the picture; +0x38: touches are wanted */
  u32 ask, ask_not, stream;                            /* bytes: ask the phone for its screen; but do not; a picture stream runs */
  u32 ui;                                              /* where it has the address of DipoClient.dll's dipo_command_request_ui, for map.c. 0: not known, then there is no map for the driver display */
} places;
enum { PLACES = 9 };                                   /* from status to stream: looked for in its code */
static const places BUILDS[] = {
  { 0x4971FD1F, 0xC2ADC, 0xD038C, 0xD0390, 0xD0398, 0xD03A8, 0xD03AC, 0xD03B9, 0xD03BC, 0xD03ED, 0xBF124 },
  { 0x0F5D5C05, 0xC2ACC, 0xD037C, 0xD0380, 0xD0388, 0xD0398, 0xD039C, 0xD03A9, 0xD03AC, 0xD03DD, 0 },      /* found by zengchao0215 (Lysview, pull request 2) */
};
static const places *build = BUILDS;                   /* the one that runs, from known() on */
enum { SAID_CAMERA, SAID_CALL, SAID_MEDIA, SAID_CARPLAY, SAID_OFF, SAID_POPUP, SAID_OTHER, SAID_UNKNOWN };
enum { OWNER_CAR = 0, OWNER_PHONE = 3 };               /* 1, 2: lent to the car; 4: the phone's for a while */

static HANDLE dipo;
static u32 dipo_id;
static HANDLE (*open_process)(DWORD, BOOL, DWORD);
static BOOL (*read_memory)(HANDLE, const void *, void *, DWORD, DWORD *), (*write_memory)(HANDLE, void *, const void *, DWORD, DWORD *);

static int peek(u32 at, void *to, u32 n)
{
  DWORD got = 0;
  return read_memory(dipo, (const void *)at, to, n, &got) && got == n;
}
static u32 word(u32 at) { u32 v = 0; return peek(at, &v, 4) ? v : 0; }
static int poke(u32 at, const void *from, u32 n)
{
  DWORD put = 0;
  if (write_memory(dipo, (void *)at, from, n, &put) && put == n) return 1;
  LOGE("[car] writing %u bytes at %x failed, error %u", n, at, GetLastError());
  return 0;
}
static int poke_word(u32 at, u32 v) { return poke(at, &v, 4); }
int dipo_peek(u32 at, void *to, u32 n) { return peek(at, to, n); }
int dipo_poke(u32 at, const void *from, u32 n) { return poke(at, from, n); }
HANDLE dipo_process(void) { return dipo; }
u32 dipo_ui;

typedef struct { DWORD size, usage, id, heap, module, threads, parent; LONG priority; DWORD flags; wchar_t exe[260]; DWORD base, key; } process_entry;

static int rival;                                      /* Lysview runs: it writes the same places, and does not know of alone() */
/* which programs run: gives DiPO.exe's number, and tells the log who has come and gone */
static u32 programs(void)
{
  static HANDLE (*snapshot)(DWORD, DWORD);
  static BOOL (*done)(HANDLE), (*first)(HANDLE, void *), (*next)(HANDLE, void *);
  static process_entry p;
  static struct { u32 id; int there; wchar_t exe[32]; } have[96];
  static int n, before;
  static const wchar_t name[] = L"dipo.exe", *const others[] = { L"lysview.exe", L"lyscarplay.exe", L"carplayfull.exe", L"paneldrive.exe", L"sensuscarplay.exe", 0 };
  u32 id = 0;
  int i;
  if (!snapshot) {
    HANDLE t = dll_load("toolhelp.dll"), core = dll_load("coredll.dll");
    open_process = dll_function(core, "OpenProcess"); read_memory = dll_function(core, "ReadProcessMemory"); write_memory = dll_function(core, "WriteProcessMemory");
    done = dll_function(t, "CloseToolhelp32Snapshot"); first = dll_function(t, "Process32First"); next = dll_function(t, "Process32Next");
    snapshot = dll_function(t, "CreateToolhelp32Snapshot");
  }
  if (!snapshot || !done || !first || !next || !open_process || !read_memory || !write_memory) return 0;
  HANDLE h = snapshot(2 | 0x40000000, 0);              /* programs, without their heaps */
  if (h == INVALID_HANDLE_VALUE) return 0;
  for (i = 0; i < n; i++) have[i].there = 0;
  rival = 0;
  p.size = sizeof p;
  for (int ok = first(h, &p); ok; ok = next(h, &p)) {
    for (i = 0; name[i] && (p.exe[i] | 32) == (name[i] | 32); i++) ;
    if (!name[i] && !p.exe[i]) id = p.id;
    for (int j = 0; others[j]; ++j) {
      const wchar_t *other = others[j];
      for (i = 0; other[i] && (p.exe[i] | 32) == (other[i] | 32); i++) ;
      if (!other[i] && !p.exe[i]) { rival = 1; break; }
    }
    for (i = 0; i < n && have[i].id != p.id; i++) ;
    if (i == 96) continue;
    if (i == n) {
      n++; have[i].id = p.id;
      for (int k = 0; k < 32; k++) if (!(have[i].exe[k] = k < 31 ? p.exe[k] : 0)) break;
      if (before) LOG("[unit] %S has started", have[i].exe);
    }
    have[i].there = 1;
  }
  done(h);
  for (i = 0; i < n; ) if (have[i].there) i++; else { LOG("[unit] %S has ended", have[i].exe); have[i] = have[--n]; }
  before = 1;
  return id;
}

/* Two apps on this core must not both write. The first one has this name for as long as it runs; the unit takes it back when the app ends, however it does. */
static int alone(void)
{
  static HANDLE mine;
  if (mine) return 1;
  HANDLE unit = LoadLibraryW(L"coredll.dll");          /* asked for by name: no app that ran in a car has needed it, and an app that needs what is not there does not start */
  void (*clear)(DWORD) = unit ? GetProcAddressW(unit, L"SetLastError") : 0;
  if (!clear) return -1;                               /* cannot distinguish a stale error */
  clear(0);
  HANDLE h = CreateMutexW(0, 0, L"CarPlayCoreOwner");
  if (!h) return -1;
  DWORD error = GetLastError();
  if (error) { CloseHandle(h); return error == 183 ? 0 : -1; }
  mine = h;
  return 1;
}

/* Which build runs, by the checksum of its code. That does not say whether our places are right for it. But its code has the address of each of
 * them, as whole words, wherever it uses one (4 to 19 times each in 4971FD1F). So a build of which one is not there is left alone too. */
static int known(void)
{
  static u32 part[1024];
  u32 sum = 0x811C9DC5u, seen[PLACES] = { 0 };
  const places *b = BUILDS, *end = BUILDS + sizeof BUILDS / sizeof *BUILDS;
  for (int again = 0; again < 2; again++) {
    for (u32 at = CODE; at < CODE + CODE_BYTES; at += sizeof part) {
      if (!peek(at, part, sizeof part)) { LOGE("[car] DiPO.exe cannot be read at %x, error %u", at, GetLastError()); return LINK_CLOSED; }
      for (int i = 0; i < 1024; i++) {
        if (!again) sum = (sum ^ part[i]) * 0x01000193u;
        else for (int k = 0; k < PLACES; k++) seen[k] += part[i] == (&b->status)[k];
      }
    }
    if (again) break;
    while (b < end && b->sum != sum) b++;
    if (b == end) { LOGE("[car] this DiPO.exe is another one: %x. Nothing is changed", sum); return LINK_OTHER; }
  }
  LOG("[car] this DiPO.exe is %x; its code has our places %u %u %u %u %u %u %u %u %u times", sum, seen[0], seen[1], seen[2], seen[3], seen[4], seen[5], seen[6], seen[7], seen[8]);
  for (int k = 0; k < PLACES; k++) if (!seen[k]) { LOGE("[car] it does not use %x. Nothing is changed", (&b->status)[k]); return LINK_OTHER; }
  build = b; dipo_ui = b->ui;
  return LINK_READY;
}

/* ---- the call that the menu makes. The menu's programs call each other through shared memory: a number of the function and its
 * arguments go into the callee's queue, and two events are set: one for a callee that is in a call already, one that wakes it. After the
 * answer it waits, without a limit, for the first event once more, and does nothing else until then: no iPhone, no touches, no menu.
 * Shared memory of theirs has its size in front, 4 bytes. ---- */
typedef struct { u32 bytes, room, put, got, state, data[4]; } queue;
enum { QUEUE_ROOM = 0x10400, FREE = 0, CALLED = 1, DONE = 4 };      /* 2: it runs, 3: its answer did not fit */
static volatile queue *calls;
static HANDLE calls_lock, calls_event, calls_wake;
static u32 last_call, called;

/* Only the CarPlay worker uses this view and these three handles.
 * shared() already closed the mapping handle. The video ring has its own reader. */
static void close_calls(void)
{
  if (calls) UnmapViewOfFile((const void *)calls);
  if (calls_event) CloseHandle(calls_event);
  if (calls_lock) CloseHandle(calls_lock);
  if (calls_wake) CloseHandle(calls_wake);
  calls = 0;
  calls_event = calls_lock = calls_wake = 0;
  last_call = called = 0;
}

static void *shared(const wchar_t *name)               /* only if it is there already */
{
  HANDLE h = CreateFileMappingW(INVALID_HANDLE_VALUE, 0, PAGE_READWRITE, 0, 0x100, name);
  if (h && GetLastError() != 183) { CloseHandle(h); h = 0; }
  void *p = h ? MapViewOfFile(h, 2, 0, 0, 0) : 0;
  if (h) CloseHandle(h);
  if (!p) LOGE("[car] there is no shared memory %S", name);
  return p;
}

static int find_calls(void)
{
  static wchar_t w[80];
  const u8 *list = shared(L"UI_FUNCDB_SHAREDINFO_MEMORY");
  if (!list) return 0;
  list += 4;
  int n = *(const int *)(list + 0x80), i, mine = -1;
  for (i = 0; i < n && i < 40; i++) {
    u32 id = *(const u32 *)(list + 0x2888 + 4 * i);
    if (id == dipo_id) mine = i;
  }
  if (mine >= 0) {
    const wchar_t *wake = (const wchar_t *)(list + 0x1488 + 128 * mine);
    LOG("[car] called as %d: %S, woken by %S", mine, (const wchar_t *)(list + 0x88 + 128 * mine), wake);
    calls_wake = CreateEventW(0, 0, 0, wake);
  }
  UnmapViewOfFile(list - 4);
  if (mine < 0) { LOGE("[car] DiPO.exe is not among the %d programs that can be called", n); return 0; }
  wsprintfW(w, L"UI_FUNCDB_QUEUE_FUNCTION_%02d", mine);
  calls = shared(w);
  if (!calls) { close_calls(); return 0; }
  if (calls->room != QUEUE_ROOM) {
    LOGE("[car] its queue has another form: %x %x", calls->bytes, calls->room);
    close_calls();
    return 0;
  }
  wsprintfW(w, L"UI_FUNCDB_QUEUE_SYNC_FUNCTION_%02d", mine);
  calls_lock = CreateMutexW(0, 0, w);
  wsprintfW(w, L"UI_FUNCDB_SERVER_FUNCWAIT_%02d", mine);
  calls_event = CreateEventW(0, 0, 0, w);
  if (!calls_lock || !calls_event || !calls_wake) { close_calls(); return 0; }
  return 1;
}

/* function 0: what is on the screen now. The menu fills the queue without its lock, so one that has just changed is left alone. */
static int say(u32 what)
{
  if (!calls && !find_calls()) return 0;
  for (int i = 0; i < 100; i++) {
    u32 put = calls->put, state = calls->state;
    Sleep(5);
    if (state != FREE || calls->state != FREE || calls->put != put || WaitForSingleObject(calls_lock, 200)) continue;
    int ours = calls->state == FREE && calls->put == put;
    if (ours) {
      calls->got = 0; calls->data[0] = 0; calls->data[1] = what; calls->put = 8;
      __sync_synchronize();
      calls->state = CALLED;
      SetEvent(calls_event); SetEvent(calls_wake);
    }
    ReleaseMutex(calls_lock);
    if (!ours) continue;
    u32 t = GetTickCount();
    while (calls->state < 3 && GetTickCount() - t < 2000) Sleep(1);
    /* The receiver can publish DONE before it resets its event and
     * unlocks. Use the remaining reply budget for the lock as well.
     * Never change the queue or signal completion without ownership. */
    u32 elapsed = GetTickCount() - t;
    DWORD acquired = WaitForSingleObject(calls_lock, elapsed < 2000 ? 3000 - elapsed : 1000);
    if (acquired != 0) {
      if (acquired == 0x80) ReleaseMutex(calls_lock); /* abandoned */
      LOGE("[car] menu reply lock unavailable: %u", acquired);
      return 0;
    }
    state = calls->state;
    calls->state = FREE;
    ReleaseMutex(calls_lock);
    SetEvent(calls_event);
    if (state == DONE) LOG("[car] said that %u is on the screen, done after %u ms", what, GetTickCount() - t);
    else LOGE("[car] said that %u is on the screen, but no answer: %u", what, state);
    return state == DONE;
  }
  LOGE("[car] its queue does not get free: %u", calls->state);
  return 0;
}

/* ---- what is going on in DiPO.exe ---- */
static struct { u32 settings, told, screen, input, session, status, owner, stream; } is;
static const u32 unit_size[6] = { 748, 480, 134, 86, 8, 60 }, our_size[6] = { FULL_W, FULL_H, 134, 153, 8, 60 };      /* 748 pixels are 134 mm */


/* The first iPhone after the unit's start is told the size in the settings, which is then noted down for all that follow. From then on the
 * settings only scale touches, so they have to be what the connected iPhone has. */
static int size_in(const u32 *v, int n)                /* 1: ours, 0: the unit's, -1: neither */
{
  return !memcmp(v, our_size, 4u * (u32)n) ? 1 : !memcmp(v, unit_size, 4u * (u32)n) ? 0 : -1;
}
static int set_settings(int ours)
{
  const u32 *to = ours ? our_size : unit_size;
  LOG("[car] picture size in the settings: %ux%u", to[0], to[1]);
  log_sync();
  return poke(is.settings, to, sizeof our_size);
}
static int set_told(int ours)
{
  const u32 *to = ours ? our_size : unit_size;
  LOG("[car] the next iPhone is told %ux%u", to[0], to[1]);
  log_sync();
  return poke(is.told + 0x18, to, 16) && poke_word(is.told + 0x10, to[5]);
}

static int sizes(void)                                 /* does what the page has asked for; gives carplay_size, or -1: out of reach */
{
  u32 v[6], t[4];
  int wish = new_size, alone = is.session <= 1 || !is.told;      /* no iPhone, or none has been told a size yet, though the first may be connecting */
  if (!is.settings || !peek(is.settings, v, sizeof v)) return 0;
  int has = size_in(v, 6), next = has;
  if (is.told) next = peek(is.told + 0x18, t, sizeof t) ? size_in(t, 4) : -1;      /* this iPhone, the next one */
  if (has < 0 || next < 0) {
    if (!wish) return 0;
    LOGE("[car] not the size that was expected, left alone: %ux%u, %ux%u mm, %x, %u a second; next %d", v[0], v[1], v[2], v[3], v[4], v[5], next);
    return -1;
  }
  if (wish) {
    if (is.told && next != (wish > 0) && !set_told(wish > 0)) return -1;
    if (is.told || is.session <= 1) new_size = 0;      /* or the first iPhone is just connecting: once more when it is noted down */
    next = wish > 0;
  }
  int to = alone ? next : carplay_w != FULL_W ? has : carplay_h == FULL_H ? 1 : carplay_h == (int)unit_size[1] ? 0 : has;
  if (to != has && !set_settings(to)) return -1;
  return to ? next ? 2 : 3 : next ? 1 : 0;
}

/* ---- the unit's player: its decoder is set up for 748 x 480. See guard() ---- */
enum { ALL, FIRST, NONE };                             /* what it gets of the stream: all; to be seen by the first picture; nothing */
static volatile int player_gets;
static const volatile u32 *guarded;                    /* once the guard runs: how much is in the ring */

/* SysUI's Home transition and the phone stream run on separate clocks.
 * Use the same confirmed menu sample for the page's own full-screen requests
 * and automatic returns from system views, including when playback is paused. */
enum { CAM_IDLE, CAM_INTERRUPTED, CAM_WAIT_VIDEO, CAM_READY, MSG_FULL, MSG_TILE };
enum { HOME_SETTLE_MS = 400 };
static int camera_phase, view_menu = SAID_UNKNOWN;
static void cancel_camera(void) { __atomic_store_n(&camera_phase, CAM_IDLE, __ATOMIC_RELEASE); }

/* An iPhone that has connected tells DiPO.exe who has the screen: the car. Until that has come, nothing may be noted or asked: DiPO.exe would take our
 * note back, and have the menu switch to its own CarPlay page at the phone's next word. DiPO.exe keeps something of each such word at input + 0x40: 0, 1
 * or 2. Only its keys use it, and look for 1 and 2. So a 3 put there while the iPhone connects is gone once its first word has come. */
#define NOT_YET 3u
static u32 connected;                                  /* since when; 0: it was when the app started, or it has been asked since */
static void await_word(void)                           /* at each look, whether or not the page wants the picture just then */
{
  static int put, before = -1;
  if (is.session == 4 && before != 4) connected = before >= 0 ? GetTickCount() | 1 : 0;
  before = (int)is.session;
  if (is.session != 2 && is.session != 3) { if (is.session != 4) put = 0; return; }
  if (!put && is.input) put = poke_word(is.input + 0x40, NOT_YET);
}
static int word_came(void) { return !is.input || word(is.input + 0x40) != NOT_YET; }

/* As on a 3.0 (told_first() in car30.c), DipoClient.dll makes a screen for each connection and keeps them all, but tells every iPhone what is in the first.
 * The client has the newest. What is written there reaches no iPhone from the second connection on: the size stayed until the unit restarted. From
 * Zephyre195's Lysview 2.1.0, and not proven in a car yet. So the first one counts only if it holds a size that we know. */
static u32 told_32(u32 client)
{
  enum { UI_AT = 0x730E8, LIST_AT = 0xA24FC, KIND = 0x156, COUNT = 7, ITEMS = 8, WORDS };      /* the first two: places in the library, see map.c */
  static u32 had = 99;
  u32 own = client ? word(client + 0x2C) : 0, lib = build->ui ? word(build->ui) - UI_AT : 1, list = 0, head[WORDS] = { 0 }, t[4] = { 0 }, mine[2] = { 0 };
  if (lib & 0xFFF || !peek(lib + LIST_AT, &list, 4) || !list || !peek(list, head, sizeof head) || (head[0] & 0xFFFF) != KIND) head[COUNT] = 0;
  u32 first = head[COUNT] ? word(head[ITEMS]) : 0;
  int good = first && peek(first + 0x18, t, sizeof t) && size_in(t, 4) >= 0;
  if (own && had != head[COUNT]) {                     /* once for each connection. Beside what the iPhone then sends, this says whether it is so */
    had = head[COUNT]; peek(own + 0x18, mine, sizeof mine);
    LOG("[car] DipoClient.dll keeps %u screens (list %x, kind %x). The first, which iPhones are told, %x: %ux%u%s. The client's own, %x: %ux%u",
        had, list, head[0] & 0xFFFF, first, t[0], t[1], good ? "" : ", not used", own, mine[0], mine[1]);
  }
  return good ? first : own;
}

static int read_size_records(void)
{
  u32 client;
  if (!peek(build->client, &client, 4)) return 0;
  is.settings = client ? word(client + 0x3C) : 0; is.told = told_32(client);
  if (is.settings) is.settings += 0x60;
  return 1;
}

static int look(void)                                  /* 0: DiPO.exe is not there any more */
{
  static u32 told[4] = { 99, 99, 99, 99 };
  u8 stream = 0;
  if (!read_size_records()) return 0;
  is.screen = word(build->screen); is.input = word(build->input);
  is.session = word(build->session); if (!peek(build->status, &is.status, sizeof is.status)) is.status = SAID_UNKNOWN;
  is.owner = is.screen ? word(is.screen + 0x1C) : 0;
  peek(build->stream, &stream, 1); is.stream = stream;
  u32 turns = word(build->input + 4), route = turns ? word(turns + 8) : 0;      /* DiPOAppAppState: who guides. A route in the car's own navigation ends the iPhone's, and the other way round */
  if (route <= 2 && (int)route != carplay_route) LOG("[car] a route is guided by %s", !route ? "nobody" : route == 1 ? "the iPhone" : "the car's own navigation, which ends one of the iPhone's");
  if (route <= 2) carplay_route = (int)route;
  if (guarded && !is.stream && (player_gets == ALL || !*guarded)) player_gets = FIRST;
  if (told[0] != is.session || told[1] != is.status || told[2] != is.owner || told[3] != is.stream)
    LOG("[car] iPhone %u, on the screen %u, owner %u, stream %u", told[0] = is.session, told[1] = is.status, told[2] = is.owner, told[3] = is.stream);
  await_word();
  int phone = is.session == 3 || is.session == 4;
  static int refused;                                  /* then the page says that it is out of reach */
  int size = refused ? 0 : sizes();
  if (size < 0) refused = 1;
  if (refused) size = new_size = 0;
  carplay_size = size;
  carplay_link = refused ? LINK_CLOSED : phone ? LINK_PHONE : LINK_READY;
  return 1;
}

/* ---- the picture's place, for touches ---- */
/* Each control can disappear or acquire its own layout during unplug.
 * Keep the previous and applied rectangles only for successful changes. */
typedef struct { u32 input, object, before[4], applied[4]; } touch_area;
static touch_area input_area, thread_area;

static void remember_area(touch_area *area, u32 object, const u32 *before, const u32 *applied)
{
  if (area->input != is.input || area->object != object || memcmp(area->applied, before, 16))
    memcpy(area->before, before, 16);
  area->input = is.input;
  area->object = object;
  memcpy(area->applied, applied, 16);
}

static void place_touches(const u32 *a)
{
  if (!is.input) return;
  u32 v[4], thread = word(is.input + 8);
  if (peek(is.input + 0xC, v, 16) && memcmp(v, a, 16)) {
    LOG("[car] touches: from %u,%u %ux%u to %u,%u %ux%u", v[0], v[1], v[2], v[3], a[0], a[1], a[2], a[3]);
    if (poke(is.input + 0xC, a, 16)) remember_area(&input_area, is.input, v, a);
  }
  if (thread && peek(thread + 0xF0, v, 16) && memcmp(v, a, 16) && poke(thread + 0xF0, a, 16))
    remember_area(&thread_area, thread, v, a);
}

static void restore_touches(void)
{
  u32 v[4];
  if (is.input && input_area.input == is.input && word(build->input) == is.input &&
      peek(is.input + 0xC, v, 16) &&
      !memcmp(v, input_area.applied, 16) && word(build->input) == is.input)
    poke(is.input + 0xC, input_area.before, 16);
  u32 thread = thread_area.object;
  if (is.input && thread_area.input == is.input && word(build->input) == is.input &&
      word(is.input + 8) == thread && peek(thread + 0xF0, v, 16) &&
      !memcmp(v, thread_area.applied, 16) && word(build->input) == is.input && word(is.input + 8) == thread)
    poke(thread + 0xF0, thread_area.before, 16);
  input_area.input = thread_area.input = 0;
}

/* ---- taking the screen for the phone, and giving it back ---- */
/* Who has the screen, for us. One variable, and it changes only in turn_to():
 *   IDLE     not to be shown, or no iPhone
 *   CONNECTING  to be shown, and the iPhone's connection is not complete yet
 *   WAITING  to be shown, and the car has the screen: the phone is asked as soon as the menu says something that allows it
 *   OURS     the phone has the screen and its picture is here
 *   LENT     it was ours, and the car has it for the camera, a call or while the screen is dark
 * IDLE -> CONNECTING -> WAITING -> OURS -> LENT -> WAITING; OURS -> WAITING where the menu takes the screen for good; from all to IDLE at the end.
 * What leads from one to the next is what DiPO.exe has noted. That stays until the next word, so it does not matter when it is read. */
enum { IDLE, CONNECTING, WAITING, OURS, LENT };
static int phase;
static void turn_to(int next)
{
  static const char *const names[] = { "idle", "connecting", "waiting", "ours", "lent" };
  if (next == phase) return;
  LOG("[car] the screen: %s -> %s", names[phase], names[next]);
  phase = next;
}
static const u8 no = 0;
static u32 said;                                       /* what the menu itself said last */

static int wait_status(u32 v)                          /* a call is only noted down; its one thread for all of this comes to it later */
{
  u32 t = GetTickCount();
  for (; GetTickCount() - t < 3000; Sleep(5)) {
    u32 owner = v == SAID_CARPLAY ? word(is.screen + 0x1C) : OWNER_CAR;
    if (owner == 1 || owner == 2) break;               /* the camera or a call was quicker: take() goes on from there */
    if (word(build->status) == v) { LOG("[car] %u taken in after %u ms", v, GetTickCount() - t); return 1; }
  }
  LOGE("[car] %u is not taken in", v);
  return 0;
}

/* While the camera, a call or a dark screen has the screen that was ours, it is lent to the car. If the menu says "CarPlay" at the end, DiPO.exe asks
 * the phone, and when that answers, has the menu switch to its own CarPlay page, which ends this app. Nothing done after that word would be sure to
 * come before the answer. But DiPO.exe passes over a word that it has noted already. So "CarPlay" is noted while the screen is still lent: then only
 * another word gives the screen back, and of "CarPlay" there remains the mark at input + 0x38, which stays. Both can be read at any later time. */
static u32 lent_word, lent_over;                       /* what the menu said; since when it is over */
static int is_lent(void) { return is.owner == 1 || is.owner == 2; }
static void lend(void)
{
  turn_to(LENT); lent_word = is.status; carplay_lent = 1;
  if (is.input) poke_word(is.input + 0x38, 0);         /* DiPO.exe does the same, but only after it has noted the word: until then the mark is an old one */
  LOG("[car] the screen is lent; \"CarPlay\" is noted meanwhile: %d", poke_word(build->status, SAID_CARPLAY));
}

/* As the screen is already noted as the phone's, DiPO.exe asks the phone but does not ask the menu to switch to its own CarPlay page,
 * which would end this one. Then its note of what the menu said is put back, so that the menu's next word counts as news. */
static int take(void)
{
  static const u8 yes = 1;
  said = is.status;
  LOG("[car] asking the phone for its screen; the menu said %u", said);
  log_sync();
  if (!is.screen || !poke_word(is.screen + 0x1C, OWNER_PHONE)) return 0;
  if (!poke_word(build->ask_kind, 0) || !poke(build->ask_not, &no, 1) || !poke(build->ask, &yes, 1) || !say(SAID_CARPLAY)) { poke(build->ask, &no, 1); poke_word(is.screen + 0x1C, is.owner); return 0; }
  turn_to(OURS);
  int in = wait_status(SAID_CARPLAY);
  if (in) poke_word(build->status, said);
  /* The camera or a call may have come in between. Its word may be the one that was just written over, but who has the screen was noted before that. */
  is.status = word(build->status); is.owner = word(is.screen + 0x1C);
  if (is_lent()) {
    if (is.status == said || is.status == SAID_CARPLAY) is.status = is.owner == 2 ? SAID_CAMERA : SAID_OFF;
    LOG("[car] the car took the screen at the same moment");
    lend();
    return 1;
  }
  return in;
}

static void give_back(int restart)
{
  if (phase != OURS) return;
  turn_to(WAITING);
  if (!peek(build->status, &is.status, sizeof is.status)) is.status = SAID_UNKNOWN;
  is.owner = word(is.screen + 0x1C);
  LOG("[car] giving the screen back; the menu said %u, owner %u", is.status, is.owner);
  if (is.status != said) return;                       /* the menu has done it */
  poke(build->ask, &no, 1);                                   /* if it has not asked yet, it must not: the phone's answer would bring up the unit's own CarPlay */
  if (is.owner >= OWNER_PHONE && poke_word(build->status, SAID_CARPLAY)) {
    /* During a restart the phone has stopped. Leaving its actual status
     * lets a new factory request through even before the next take(). */
    if (say(SAID_OTHER) && wait_status(SAID_OTHER) && !restart) poke_word(build->status, said);
  }
}

/* LENT, after each look() */
static void lent_look(u32 now)
{
  int marked = is.input && word(is.input + 0x38) == 1;
  if (is_lent() && is.status != SAID_CARPLAY) { lend(); return; }      /* a call during the camera, or the like */
  if (is_lent() && !marked) { is.status = lent_word; return; }
  turn_to(WAITING); carplay_lent = 2; lent_over = now;
  LOG("[car] no longer lent; the menu says %u, owner %u, \"CarPlay\" %d", is.status, is.owner, marked);
  if (is_lent()) { if (say(SAID_OTHER)) wait_status(SAID_OTHER); }       /* it said "CarPlay", which was passed over: the car takes the screen, then the phone is asked as ever */
  else if (is.status == SAID_CARPLAY && !marked) poke_word(build->status, SAID_OTHER);      /* our note came just after the menu's word */
  is.status = word(build->status); is.owner = word(is.screen + 0x1C);
}

/* the app ends meanwhile: DiPO.exe is to take in the menu's next word, or the one that it passed over */
static void lent_end(void)
{
  if (phase == LENT && word(build->status) == SAID_CARPLAY) {
    int marked = is.input && word(is.input + 0x38) == 1;
    poke_word(build->status, lent_word);
    if (marked) say(SAID_CARPLAY);
  }
  carplay_lent = 0;
}

/* ---- the ring. A record is its length, the data, and zeros up to a multiple of 4; it goes on at the start of the data where it does not
 * fit. Each picture is two records: 8 bytes of time, then H.264. The writer moves `put` on after the length and after the data. */
#define RING 0x70800u
typedef struct { u32 magic, put, got, used, readers, stop; u8 data[RING]; } ring_map;      /* stop: the reader is to end, once it is empty */
static volatile ring_map *ring;
static HANDLE ring_lock, ring_event;
static u8 *picture;
static u32 at, seen, was_behind;                       /* where we are; `put` a round ago: what is before it has surely arrived in memory */
static u32 first_seen, got_before, got_moved;
static int begun, need_key, lost;
static struct { u32 pictures, bytes, keys, most, freed; } count;
static u32 keys_all;
u32 carplay_keys(void) { return keys_all; }
static u32 came;                                       /* when the last picture did */
static h264_sps stream_is;

/* The unit's player is set up for 748 x 480 and its decoder fails with anything larger. So larger pictures are taken out before it sees them,
 * and it goes on waiting for its first one, as it does while nothing moves on the phone. Of the threads that wait for the ring's event only the
 * most urgent one is woken: this one. Two signals are not for it and are given back: "stop", for which the player is waited for, and pictures of
 * the unit's own size. read_ring() finds the pictures all the same, as it goes by `put` only. This runs from an iPhone's connection on, as the
 * unit's own CarPlay page may be the one that asks for the pictures. */
static struct { u32 hidden, slipped; } gate;

static int first_is_large(void)                        /* at `got`: 8 bytes of time with their length, a picture's length, its first unit's length, that unit */
{
  u8 b[64];
  h264_sps s;
  for (u32 i = 0; i < sizeof b; i++) b[i] = ring->data[(ring->got + 16 + i) % RING];
  u32 n = (u32)b[0] << 24 | b[1] << 16 | b[2] << 8 | b[3];
  return h264_read_sps(&s, b + 4, n < 60 ? n : 60) && (s.width > (int)unit_size[0] || s.height > (int)unit_size[1]);
}

static DWORD guard(void *unused)
{
  u32 left = 0;                                        /* where `got` was put last */
  (void)unused;
  touch_stack(2);
  while (!ending) {
    if (player_gets == ALL) { Sleep(20); continue; }
    DWORD r = WaitForSingleObject(ring_event, 100);
    if (r && r != 258) { LOGE("[ring] its event cannot be waited for: %x", r); player_gets = ALL; continue; }
    r = WaitForSingleObject(ring_lock, 1000);
    if (r && r != 0x80) continue;                      /* 0x80: ours, though another program ended with it */
    if (ring->used) {
      if (player_gets == FIRST) player_gets = !ring->stop && first_is_large() ? NONE : ALL;
      if (player_gets == NONE && ring->got != left) gate.slipped++;
      if (player_gets == NONE && *(volatile u32 *)(ring->data + ring->got % RING) == 8) { ring->got = ring->put; ring->used = 0; gate.hidden++; }
    }
    left = ring->got;
    int others = ring->used || ring->stop;
    if (others) SetEvent(ring_event);
    ReleaseMutex(ring_lock);
    if (others) Sleep(10);                             /* so that it is the other one that waits now */
  }
  return 0;
}

static int open_ring(void)
{
  if (!ring) {
    volatile ring_map *r = shared(L"DIPOQUEUEMEM");
    if (!r) return 0;
    if (r->magic != 0x11435612) { LOGE("[ring] another form: %x", r->magic); UnmapViewOfFile((void *)r); return 0; }
    ring_lock = CreateMutexW(0, 0, L"DIPOQUEUELOCK"); ring_event = CreateEventW(0, 0, 0, L"DIPOQUEUEEVENT");
    if (!ring_lock || !ring_event || !(picture = ihu_alloc(RING))) {
      if (ring_lock) CloseHandle(ring_lock);
      if (ring_event) CloseHandle(ring_event);
      ring_event = ring_lock = 0;
      UnmapViewOfFile((void *)r);
      return 0;
    }
    ring = r;
    if (thread_start("guard", guard, 0, 0, 100)) guarded = &r->used;
  }
  at = seen = ring->put; was_behind = 0;
  got_before = ring->got; got_moved = GetTickCount();
  begun = 0; first_seen = 0; need_key = 1; lost = 0;
  LOG("[ring] open: put %u, got %u, used %u, %u open it", ring->put, ring->got, ring->used, ring->readers);
  return 1;
}

static void show_picture(u32 n, u32 now)
{
  static int odd;
  h264_info i;
  h264_take(&i, picture, n);
  if (!i.starts || i.bad) { if (odd++ < 5) { char h[80]; LOGE("[ring] %u bytes that are no H.264: %s", n, hex_text(h, sizeof h, picture, n, 16)); } return; }
  count.pictures++; bench_input(); count.bytes += n; came = now;
  if (n > count.most) count.most = n;
  if (i.sps) {
    h264_sps s = {0};
    char h[200];
    LOG("[ring] settings in %u bytes, units %x: %s", n, i.types, hex_text(h, sizeof h, i.sps, i.sps_bytes, 40));
    if (!h264_read_sps(&s, i.sps, i.sps_bytes) || s.width <= 0 || s.height <= 0 || s.width > FULL_W || s.height > FULL_H) { LOGE("[ring] a picture of %dx%d cannot be shown", s.width, s.height); return; }
    if (s.width != stream_is.width || s.height != stream_is.height || !carplay_w) {
      stream_is = s;
      LOG("[ring] the phone sends %dx%d, profile %d, level %d", s.width, s.height, s.profile, s.level);
      video_start((s.width + 15) & ~15, (s.height + 15) & ~15, 0, 0, s.width, s.height);      /* whole blocks, of which the last ones are cut off */
      carplay_x = FULL_X + (FULL_W - s.width) / 2; carplay_y = FULL_Y + (FULL_H - s.height) / 2; carplay_h = s.height; carplay_w = s.width;
    }
    need_key = 0;
  }
  if (i.types & 1 << 5) { count.keys++; keys_all++; }
  if (need_key) return;                                /* nothing to begin with yet */
  video_push(picture, n, now, i.body == ~0u);          /* settings alone go in front of the next picture */
}

static void read_ring(u32 now)
{
  /* Snapshot the producer once. A header can be published before its payload.
   * Keep the cursor in place until the complete padded record is available. */
  u32 end = ring->put;
  __sync_synchronize();
  if (end > RING || at > RING || ((end | at) & 3u)) { lost = 1; return; }
  seen = end;
  u32 behind = (end - at + RING) % RING;
  if (behind < was_behind) { LOGE("[ring] overtaken by the writer"); at = seen; was_behind = 0; lost = 1; return; }
  if (ring->got != got_before || !ring->used) { got_before = ring->got; got_moved = now; if (first_seen) begun = 1; }
  if (!begun) {                                        /* the unit's player goes first: it gets its decoder before we ask for one */
    was_behind = behind;
    if (behind && !first_seen) { first_seen = now; got_moved = now; LOG("[ring] something comes"); }
    if (!first_seen || now - first_seen < 2000) return;
    LOG("[ring] the unit's player has taken nothing for two seconds");
    begun = 1;
  }
  int room;
  while ((room = video_room()) > 1) {
    u32 available = (end - at + RING) % RING;
    if (available <= 4) break;
    if (at == RING) at = 0;
    u32 n = *(volatile u32 *)(ring->data + at);
    if (!n || n > RING - 8) { LOGE("[ring] a length of %x at %u", n, at); at = end; lost = 1; break; }
    u32 padded = (n + 3u) & ~3u;
    if (padded > available - 4) break;
    u32 from = (at + 4) % RING, part = RING - from;
    if (n < part) part = n;
    copy_fast(picture, (const void *)(ring->data + from), part);
    if (n > part) copy_fast(picture + part, (const void *)ring->data, n - part);
    u32 next = (from + padded) % RING;
    if ((ring->put - at + RING) % RING < behind) { LOGE("[ring] overtaken by the writer while reading"); at = ring->put; lost = 1; break; }
    behind = (ring->put - next + RING) % RING;
    at = next;
    if (n != 8 && phase == OURS) show_picture(n, now);
  }
  was_behind = (ring->put - at + RING) % RING;
  if (ring->used > RING / 2 && now - got_moved > 1000 && was_behind < RING / 4 && !WaitForSingleObject(ring_lock, 20)) {
    ring->got = ring->put; ring->used = 0;             /* the unit's player does not read: the writer would wait for it, half a second for each picture */
    SetEvent(ring_event);
    ReleaseMutex(ring_lock);
    if (!count.freed++) LOG("[ring] the unit's player does not read any more: the ring is emptied for it");
    got_moved = now;
  }
}

static u32 free_memory(void)                           /* in MB, of the whole unit */
{
  static void (*status)(u32 *);
  u32 m[8] = { sizeof m };
  if (!status) status = dll_function(dll_load("coredll.dll"), "GlobalMemoryStatus");
  if (status) status(m);
  return m[3] >> 20;
}

/* ---- the full size is set as soon as the unit has started the app, as the iPhone connects at about the same time. data\\full-try is there for
 * the first minute of that: if a start finds it, the last one ended badly, and this one leaves the size alone. ---- */
enum { SETTLE_MS = 60000 };
static u32 trying;                                     /* since when; 0: not */
static const wchar_t *kept(wchar_t *w, const wchar_t *name) { wsprintfW(w, L"%s%s", core->data, name); return w; }      /* from several threads: the room is the caller's */
static int there(const wchar_t *name) { wchar_t w[300]; return GetFileAttributesW(kept(w, name)) != 0xFFFFFFFFu; }
static void no_mark(const wchar_t *name) { wchar_t w[300]; DeleteFileW(kept(w, name)); }
static int leave_mark(const wchar_t *name)
{
  wchar_t w[300];
  HANDLE h = CreateFileW(kept(w, name), GENERIC_WRITE, 0, 0, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0);
  if (h == INVALID_HANDLE_VALUE) { LOGE("[car] %S cannot be written, error %u", name, GetLastError()); return 0; }
  CloseHandle(h);
  return 1;
}
int has_mark(const wchar_t *name) { return there(name); }
void keep_mark(const wchar_t *name, int on) { if (on) leave_mark(name); else no_mark(name); }

/* the map for the driver display: whether it was on, and whether the unit went down with it (map.c) */
void map_mark(int rate) { keep_mark(L"dim-30", rate == 30); keep_mark(L"dim-60", rate == 60); }
void map_trying(int on) { if (on) leave_mark(L"map-try"); else { no_mark(L"map-try"); no_mark(L"map-try-2"); } }
void map_asking(int on) { static int is; if (is != on) keep_mark(L"key-try", is = on); }
static void map_remembered(void)
{
  if (there(L"key-try")) { LOGE("[map] the last start ended while the iPhone was asked for a whole picture of the map: not asked any more"); no_mark(L"key-try"); leave_mark(L"key-bad"); }
  int rate = there(L"dim-60") ? 60 : there(L"dim-30") ? 30 : 0;
  dim_chip = there(L"map-chip");                       /* up to 0.3.0 the page had a choice, in dim-chip: not read any more */
  if (there(L"soft-try")) { LOGE("[map] the last start ended while the processor's decoder began: the unit's own is used"); no_mark(L"soft-try"); dim_chip = 1; leave_mark(L"map-chip"); }
  if (!rate) return;
  if (there(L"map-try-2") && there(L"map-try")) { LOGE("[map] twice the unit went down while the iPhone connected: it is left off"); map_trying(0); map_mark(0); dim_state = DIM_GIVEN_UP; return; }
  if (there(L"map-try")) { LOG("[map] the unit went down while the iPhone connected"); leave_mark(L"map-try-2"); no_mark(L"map-try"); }
  LOG("[map] it was on, %d a second", rate);
  map_was_on(rate);
}

/* "theirs" persists the last factory page. A tile can be visible briefly
 * during startup. Only an active preview may provisionally claim the size. */
enum { NO_PREFERENCE, KEEP_STOCK, RESTORE_FULL, TEMPORARY_STOCK };
static int theirs, suppressed, preview_size;
static int preview_closing;
void carplay_preview_closing(int closing)
{
  __atomic_store_n(&preview_closing, closing, __ATOMIC_RELEASE);
}

static void factory_size(void)
{
  new_size = 0;
  /* Leave replacements, unreadable records and other layouts alone.
   * The active picture and the next phone can have different sizes. */
  u32 previous = is.told, settings = is.settings, t[4], v[6];
  if (carplay_size && read_size_records()) {
    if (previous && is.told == previous && peek(previous + 0x18, t, sizeof t) && size_in(t, 4) == 1)
      set_told(0);
    if (settings && is.settings == settings && peek(settings, v, sizeof v) && size_in(v, 6) == 1)
      set_settings(0);
    log_sync();
  }
}


static void first_size(void)
{
  if (there(L"full-try")) {
    suppressed = 1;
    LOG("[car] the last start ended within a minute, so the size is left alone this time");
    no_mark(L"full-try");
    return;
  }
  if (there(L"theirs")) { theirs = RESTORE_FULL; return; }
  if (!leave_mark(L"full-try")) return;
  trying = GetTickCount() | 1;                         /* perhaps one ahead of the clock */
  new_size = 1;
}

/* ---- the thread that does all this ---- */
/* Only the worker can confirm fresh video. The GUI consumes READY once,
 * even if SysUI declines the request. */
static int touches_paused;
static u32 last_full, released_at, buffered_at_take, confirmed_at, resumed_at;
static int was_full;

int carplay_allow_full_request(void)
{
  int menu = __atomic_load_n(&view_menu, __ATOMIC_ACQUIRE);
  if (menu == SAID_CAMERA) {
    /* A brief 4 -> 2 -> 3 closes playback. The QML opening timer can
     * then fire before the camera is gone. Remember that request only
     * for the open tile and let the worker validate the resumed stream. */
    if (full == PLACE_TILE && carplay_link == LINK_PHONE) {
      int idle = CAM_IDLE;
      __atomic_compare_exchange_n(&camera_phase, &idle, CAM_INTERRUPTED, 0, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE);
    }
    return 0;
  }
  if (menu == SAID_CALL || menu == SAID_POPUP || menu == SAID_OFF || (unsigned)menu >= SAID_UNKNOWN) return 0;
  return __atomic_load_n(&camera_phase, __ATOMIC_ACQUIRE) == CAM_IDLE;
}

int carplay_camera_ready(void) { return __atomic_load_n(&camera_phase, __ATOMIC_ACQUIRE) == CAM_READY; }
int carplay_camera_consume(void)
{
  /* On Home, the menu can leave camera mode and deliver a fresh frame
   * while SysUI still reports the old full layout. Give its tile update
   * one short settling interval, never the whole five-second video wait. */
  if (full == PLACE_FULL && GetTickCount() - __atomic_load_n(&resumed_at, __ATOMIC_ACQUIRE) < HOME_SETTLE_MS)
    return 0;
  int ready = CAM_READY;
  if (!__atomic_compare_exchange_n(&camera_phase, &ready, CAM_IDLE, 0, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) return 0;
  /* Do not act on a stale sample if the menu worker has stopped polling. */
  int menu = __atomic_load_n(&view_menu, __ATOMIC_ACQUIRE);
  return (menu == SAID_MEDIA || menu == SAID_OTHER) &&
         GetTickCount() - __atomic_load_n(&confirmed_at, __ATOMIC_ACQUIRE) <= 200;
}

static void observe_menu(u32 now)
{
  int taken = phase == OURS;
  int camera = __atomic_load_n(&camera_phase, __ATOMIC_ACQUIRE);
  // The borrowed display keeps the original camera/call status until the
  // menu gives it back. Never mistake its temporary label for a new view.
  int normal = is.status == SAID_MEDIA || is.status == SAID_OTHER;
  int playing = taken && is.status == said && is.owner == OWNER_PHONE && is.stream &&
                carplay_live == LIVE_YES && video_pictures != buffered_at_take;
  if (is.status == SAID_CAMERA || is.status == SAID_CALL || is.status == SAID_POPUP ||
      is.status == SAID_OFF || is.status >= SAID_UNKNOWN)
    __atomic_store_n(&touches_paused, 1, __ATOMIC_RELEASE);
  else if (playing) __atomic_store_n(&touches_paused, 0, __ATOMIC_RELEASE);

  static int interrupted_by;
  int next = camera;
  /* iPlayView #154 and CarPlay Core #7. Only follow a full -> tile
   * transition observed inside the message. Leave Home alone before
   * and after it, and never carry this request across another overlay. */
  if (is.status == SAID_POPUP && !rival) {
    int began_full = camera == CAM_IDLE && was_full && taken && now - last_full <= 250;
    int watching = camera == MSG_FULL || camera == MSG_TILE;
    if (full == PLACE_FULL && (began_full || camera == MSG_FULL)) next = MSG_FULL;
    else if (full == PLACE_TILE && watching) next = MSG_TILE;
    else next = CAM_IDLE;
    was_full = 0;
  } else if (camera == MSG_FULL || camera == MSG_TILE) {
    next = CAM_IDLE;
    if (camera == MSG_TILE && normal && full == PLACE_TILE && !rival) {
      interrupted_by = SAID_POPUP;
      released_at = now;
      next = CAM_WAIT_VIDEO;
    }
  } else if (interrupted_by == SAID_POPUP && (camera == CAM_WAIT_VIDEO || camera == CAM_READY) &&
             (!normal || rival || full != PLACE_TILE)) {
    /* The tile must stay open until fresh video arrives. A camera
     * starting here interrupts a tile, not a fullscreen session. */
    next = CAM_IDLE;
  } else if (is.status == SAID_CAMERA || (is.status == SAID_CALL && (camera == CAM_IDLE || interrupted_by == SAID_CALL))) {
    interrupted_by = is.status;
    /* The tile notification can precede the menu sample. Allow a short
     * ordering skew, never a previously established home-tile session. */
    if (camera != CAM_IDLE || (was_full && now - last_full <= 250 && taken))
      next = CAM_INTERRUPTED;
    was_full = 0;
  } else if (!normal || rival) {
    was_full = 0;
    next = CAM_IDLE;
  } else {
    if (camera == CAM_INTERRUPTED) { released_at = now; next = CAM_WAIT_VIDEO; }
    if (next == CAM_WAIT_VIDEO && playing) {
      __atomic_store_n(&resumed_at, now, __ATOMIC_RELEASE);
      next = CAM_READY;
    }
    if ((next != CAM_IDLE && now - released_at > 5000) || (camera == CAM_READY && !playing))
      next = CAM_IDLE;
    if (full == PLACE_FULL && playing && carplay_w == FULL_W && carplay_h == FULL_H) {
      last_full = now;
      was_full = 1;
    } else if (!playing || now - last_full > 250) was_full = 0;
  }
  if (next == CAM_READY) __atomic_store_n(&confirmed_at, now, __ATOMIC_RELEASE);
  if (next != camera && __atomic_compare_exchange_n(&camera_phase, &camera, next, 0, __ATOMIC_RELEASE, __ATOMIC_RELAXED))
    LOG("[car] fullscreen return %d -> %d, place %d", camera, next, full);
}

/* alew3 #16. Leave a compatible stream running for the factory player. */
static int stock_stream, known_small;
static int for_its_page(void)
{
  int small = stream_is.height > 0 && stream_is.width > 0 && stream_is.width <= (int)unit_size[0] && stream_is.height <= (int)unit_size[1];
  /* On a quick reversal no new size header may have arrived yet. */
  if (!stream_is.height && known_small) small = 1;
  /* The menu can have moved us to WAITING before the layout changes. */
  return (phase == OURS || phase == WAITING) && small && (full != PLACE_FULL || ending) &&
         is.stream && is.owner == OWNER_PHONE && word(build->status) == SAID_CARPLAY;
}

static void end_live(int how)
{
  was_full = 0;
  cancel_camera();
  LOG("[car] end (%d): %u pictures, %u key pictures, %u kB, the largest %u bytes, emptied %u times; decoded %u, drawn %u", how, count.pictures, count.keys, count.bytes >> 10, count.most, count.freed, video_pictures, screen_drawn);
  if (gate.hidden) LOG("[ring] the unit's player: %u pictures kept from it, %u times it was faster", gate.hidden, gate.slipped);
  gate.hidden = gate.slipped = 0;
  lent_end();
  stock_stream = for_its_page();
  known_small = 0;
  if (!stock_stream) give_back(0);
  restore_touches();
  video_stop();
  carplay_w = 0; memset(&stream_is, 0, sizeof stream_is); memset(&count, 0, sizeof count);
  turn_to(IDLE);
  carplay_live = how;
}

/* how many pictures a second come, are decoded and are drawn, every five seconds: whether the decoder and the screen keep up */
static void speed(u32 now)
{
  static u32 from, came_then, decoded_then, drawn_then;
  static int least;
  int room = video_room();
  u32 t = now - from;
  if (!from || t > 8000 || count.pictures < came_then) { from = now | 1; came_then = count.pictures; decoded_then = video_pictures; drawn_then = screen_drawn; least = room; return; }
  if (room < least) least = room;
  if (t < 5000) return;
  LOG("[speed] a second: %u came, %u decoded, %u drawn; the decoder's queue had at least %d places free", (count.pictures - came_then) * 1000 / t, (video_pictures - decoded_then) * 1000 / t, (screen_drawn - drawn_then) * 1000 / t, least);
  dim_watch((count.pictures - came_then) * 1000 / t, (video_pictures - decoded_then) * 1000 / t, (screen_drawn - drawn_then) * 1000 / t);
  from = now | 1; came_then = count.pictures; decoded_then = video_pictures; drawn_then = screen_drawn; least = room;
}

static int retry_size;
/* OURS and LENT: whether DiPO.exe has noted another word of the menu's; it does so after it has done what belongs to it. The menu's call goes through
 * memory that is open here too: only after a call is there anything to read in DiPO.exe */
static int menu_news(u32 now)
{
  if (calls && calls->data[1] != last_call) { last_call = calls->data[1]; called = now | 1; }
  if (!called) return 0;
  if ((int)(now - called) > 100) called = 0;
  return word(build->status) != (phase == OURS ? said : SAID_CARPLAY);
}

/* After a connected user leaves, the factory page may be the first one
 * shown on reconnect. Only a continuously hidden, disconnected page on
 * an ordinary menu qualifies. Never infer a choice from a system overlay. */
static int idle_layout_due(u32 now)
{
  enum { HIDDEN_MS = 1000 };
  static int had_phone, timing;
  static u32 hidden_at;
  if (full && is.session == 4) had_phone = 1;
  if (!had_phone || full || phase != IDLE || is.session != 1 ||
      carplay_link != LINK_READY || suppressed || theirs || !carplay_size ||
      (is.status != SAID_MEDIA && is.status != SAID_OTHER)) {
    timing = 0;
    return 0;
  }
  if (!timing) { hidden_at = now; timing = 1; }
  return now - hidden_at >= HIDDEN_MS;
}

/* alew3 #15 and the fresh-tile follow-up. A CarPlay menu value inherited
 * at startup or written while lending the display is not a new selection. */
static void whose_page(u32 now, int closing)
{
  static int counts, was_here, seen, tile_counted;
  static u32 since, wait;
  int here = full == PLACE_FULL;
  int opened = !closing && full == PLACE_TILE && wanted && !tile_counted &&
               (is.status == SAID_OTHER || is.status == SAID_MEDIA);
  tile_counted = here || opened || (tile_counted && full && !closing);
  if (here || is.status != SAID_CARPLAY) counts = 1;
  if (here || is.status != SAID_CARPLAY || phase == LENT) seen = 0;
  else if (counts && !seen) { seen = 1; since = now; wait = was_here ? 1000 : 0; }
  was_here = here;

  int idle = idle_layout_due(now);
  int factory = seen && now - since >= wait;
  if (here || is.session > 1) preview_size = 0;
  if (theirs && (here || opened)) {
    if (theirs == RESTORE_FULL || theirs == TEMPORARY_STOCK) {
      if (suppressed || (!trying && !leave_mark(L"full-try"))) return;
      trying = now | 1;
      new_size = 1;
      preview_size = opened && is.session <= 1 ? theirs : NO_PREFERENCE;
    }
    LOG("[car] Northline reopened after factory CarPlay, place %d", full);
    theirs = NO_PREFERENCE;
    no_mark(L"theirs");
  } else if (!theirs && (factory || idle || (preview_size && (!full || closing)))) {
    int temporary = !factory && (idle || preview_size == TEMPORARY_STOCK);
    LOG("[car] restoring factory CarPlay size, temporary %d", temporary);
    theirs = temporary ? TEMPORARY_STOCK : (carplay_size || new_size > 0 ? RESTORE_FULL : KEEP_STOCK);
    preview_size = 0;
    factory_size();
    trying = 0;
    no_mark(L"full-try");
    if (!temporary) leave_mark(L"theirs");
  } else if (factory && theirs == TEMPORARY_STOCK) {
    /* Persist only a real selection of the factory page. */
    theirs = RESTORE_FULL;
    leave_mark(L"theirs");
  }
}

/* alew3 #17. The menu change may arrive just after the page disappears. */
static int word_may_come(u32 now)
{
  enum { WORD_MS = 1000 };
  static u32 since, asked;
  if (phase != OURS || full == PLACE_FULL || carplay_link != LINK_PHONE || is.status != said) return 0;
  if (now - asked > 500) since = now;                  /* the first time since the page was there */
  asked = now;
  return now - since < WORD_MS;
}

/* Resolve the interface on the same thread that sends the taps. The session
 * worker never waits inside the loader and keeps checking for cancellation.
 * Only a new request can retry a failed lookup. */
enum { TOUCH_IDLE, TOUCH_CHECK, TOUCH_OK, TOUCH_FAILED, LIVE_NO_TOUCH = -6 };
static int touch_state;

static DWORD worker(void *unused)
{
  u32 looked = 0, listed = 0, changed = 0, since = 0, tries = 0, decoded = 0, decoded_at = 0, given = 0, reported = 0;
  int ready = 0, recovering = 0, retried = 0;
  u32 before_draw = 0, connecting = 0;
  int joining = 0, refresh = 0;
  (void)unused;
  touch_stack(8);
  /* Both idle intervals divide the usual 252 ms between status reads.
   * Keep 12 ms after a map rate is chosen, since a hidden map can
   * still need decoding. All active states keep the 4 ms interval. */
  for (;; Sleep(!ready ? 100 : phase != IDLE ? 4 : dim_rate ? 12 : 18)) {
    u32 now = GetTickCount();
    /* Only this worker changes the startup marker after initialisation. */
    if (retry_size && !ending && __atomic_exchange_n(&retry_size, 0, __ATOMIC_RELAXED) && (trying || leave_mark(L"full-try"))) {
      suppressed = 0;
      theirs = NO_PREFERENCE;
      no_mark(L"theirs");
      trying = now | 1;
      new_size = 1;
    }
    if (trying && (ending || (int)(now - trying) > SETTLE_MS)) { trying = 0; no_mark(L"full-try"); }
    if (ending) {                                      /* the unit's own CarPlay page comes next, perhaps: it needs the unit's size */
      map_leave();  /* Stop advertising DIM before restoring the center screen. */
      if (ready) factory_size();
      map_end();                    /* an orderly end: the unit did not go down */
      if (phase >= WAITING) end_live(LIVE_NO);
      close_calls();  /* after the final menu request */
      /* The display handoff and decoder stop are part of shutdown. */
      ending = 2;
      return 0;
    }
    if (ready && now - listed > 2000) { listed = now; programs(); }
    int go = wanted && full;
    int news = phase >= OURS && ready && menu_news(now);
    int closing = __atomic_load_n(&preview_closing, __ATOMIC_ACQUIRE);
    if (news || (ready && preview_size && (!full || closing)) || now - looked >= (phase || !ready ? 40u : 250u)) {
      looked = now;
      static u32 searched;
      if (!ready) {
        if (searched && now - searched < 2000) continue;
        searched = now | 1;
        if ((carplay_link < 0 && carplay_link != LINK_RIVAL) || !(dipo_id = programs())) continue;
        int exclusive = rival ? 0 : alone();
        if (exclusive < 0) {
          LOG("[car] cannot confirm exclusive access, leaving factory CarPlay alone");
          carplay_link = LINK_CLOSED;
          continue;
        }
        if (!exclusive) { if (carplay_link != LINK_RIVAL) LOG("[car] another app shows CarPlay in this way already: nothing is changed"); carplay_link = LINK_RIVAL; continue; }
        dipo = open_process(0, 0, dipo_id);
        if (!dipo) dipo = open_process(0x1F0FFF, 0, dipo_id);
        LOG("[car] DiPO.exe is process %x, handle %x, error %u", dipo_id, (u32)dipo, dipo ? 0 : GetLastError());
        carplay_link = dipo ? known() : LINK_CLOSED;
        ready = carplay_link > 0;
        continue;
      }
      int observed = look();
      /* Only a positive idle reading permits diagnostics. The page also says
       * ready during session 2, when an iPhone may already be connecting. */
      usb_idle_sample(observed && is.session == 1 && !ending ? now : 0);
      if (!observed) {
        LOGE("[car] DiPO.exe has ended");
        connecting = 0;
        cancel_camera();
        __atomic_store_n(&view_menu, SAID_UNKNOWN, __ATOMIC_RELEASE);
        stock_stream = 0;
        map_gone();
        close_calls();
        ready = 0; input_area.input = thread_area.input = 0; player_gets = ALL; carplay_link = LINK_NONE; carplay_size = 0;      /* its handle stays open: the other thread may be using it */
        if (phase >= WAITING) { turn_to(WAITING); end_live(LIVE_NO); }      /* there is nobody to give it back to */
        continue;
      }
    }
    if (!ready) continue;
    if (looked == now) {
      if (carplay_link != LINK_PHONE || is.status != SAID_CARPLAY || !is.stream || is.owner != OWNER_PHONE) stock_stream = 0;
      whose_page(now, closing);
      u32 observed = is.status;
      if (phase == LENT && observed == SAID_CARPLAY && is_lent()) is.status = lent_word;
      __atomic_store_n(&view_menu, is.status, __ATOMIC_RELEASE);
      observe_menu(now);
      is.status = observed;
    }
    /* The worker sees a system view before lend() runs. Keep the map
     * quiet from that first observation through the return interval. */
    int system_view = is.status == SAID_CAMERA || is.status == SAID_CALL ||
                      is.status == SAID_POPUP || is.status == SAID_OFF;
    map_beat(now, (int)is.session, system_view || carplay_lent);
    // The first connection can precede the shared video queue (alew3 #5).
    static u32 opened_at, attempts;
    if (carplay_link != LINK_PHONE) attempts = 0;
    else if (!ring && attempts < 5 && (!attempts || now - opened_at >= 1000)) {
      attempts++; opened_at = now; open_ring();
    }
    if (phase < WAITING) {
      recovering = retried = 0;
      /* The five-second fallback belongs to one visible connection
       * attempt. A phone can be exchanged while the page is hidden. */
      if (!go || carplay_link != LINK_PHONE) {
        connecting = 0;
        if (phase) turn_to(IDLE);
        if (carplay_live > 0) carplay_live = LIVE_NO;
        continue;
      }
      /* An iPhone that is still connecting (3) is not asked yet: its connection then takes the screen anew, and DiPO.exe has the menu switch to its
       * own CarPlay page, which ends this app (seen once in a car). The same after it has connected (4), three of eight times in cars, until its first
       * word has come: see await_word. That it was asked a second after connecting has always been well in cars, so it is not asked before that either.
       * After 5 seconds it is asked all the same. */
      static u32 checking;
      int touch = __atomic_load_n(&touch_state, __ATOMIC_ACQUIRE);
      if (touch == TOUCH_IDLE) {
        checking = now;
        __atomic_store_n(&touch_state, TOUCH_CHECK, __ATOMIC_RELEASE);
      }
      if (touch == TOUCH_FAILED || (touch == TOUCH_CHECK && now - checking >= 2000)) {
        LOGE("[touch] input unavailable, leaving playback idle");
        wanted = 0;
        if (touch == TOUCH_FAILED) __atomic_store_n(&touch_state, TOUCH_IDLE, __ATOMIC_RELEASE);
        if (phase) turn_to(IDLE);
        connecting = 0;
        carplay_live = LIVE_NO_TOUCH;
        continue;
      }
      if (is.session != 4) {
        if (!connecting) { connecting = now | 1; LOG("[car] the iPhone is still connecting: it is asked after that"); }
        turn_to(CONNECTING); carplay_live = LIVE_ASKED;
        if ((int)(now - connecting) < 5000) continue;
      } else if (connected) {
        u32 t = now - connected;
        if ((int)t < 1000 || (t < 5000 && !word_came())) { turn_to(CONNECTING); carplay_live = LIVE_ASKED; continue; }
        if (touch == TOUCH_OK) LOG("[car] connected for %u ms; the iPhone's first word has come: %d", t, word_came());
      }
      if (touch != TOUCH_OK) { carplay_live = LIVE_ASKED; continue; }
      connecting = connected = 0;
      LOG("[car] CarPlay is to be shown; size %d", carplay_size);
      known_small = joining = refresh = 0;
      tries = 0; changed = now - 1000;
      carplay_live = LIVE_ASKED;
      if (!open_ring()) { wanted = 0; end_live(LIVE_NO_RING); continue; }
      turn_to(WAITING);
    }
    if (!go || carplay_link != LINK_PHONE) {
      if (word_may_come(now)) continue;
      LOG("[car] %s", !wanted ? "stopped" : !full ? "not on the screen any more" : "the iPhone is gone");
      end_live(LIVE_NO); continue;
    }

    if (is.status != SAID_CARPLAY || full != PLACE_FULL) joining = refresh = 0;
    if (is.status >= SAID_UNKNOWN) { changed = now; continue; }
    /* Panel Drive's parking recovery, adapted for an active preview tile.
     * Do not show buffered frames or forward touches over a system surface. */
    if (system_view) {
      if (!recovering || phase == OURS) {
        LOG("[return] paused for system view %u", is.status);
        recovering = 1; retried = 0;
        carplay_live = LIVE_ASKED;
        carplay_w = 0; need_key = 1;
      }
      changed = now;
    }
    if (phase == OURS && is.status != said) {          /* the menu shows something else: a call, the camera, a message. It has taken the screen back itself */
      LOG("[car] the menu now says %u, it said %u", is.status, said);
      tries = 0; changed = now;
      if (is_lent()) lend(); else turn_to(WAITING);
    } else if (phase == LENT && looked == now) {
      lent_look(now);
      if (phase != LENT) { tries = 0; changed = now; }
    }
    if (carplay_lent == 2 && now - lent_over > 3000) carplay_lent = 0;
    /* Keep the normal three-second stale-menu guard on first entry.
     * A confirmed handoff to the 480p player can resume sooner. */
    int regular = is.status == SAID_MEDIA || is.status == SAID_OTHER;
    int returning = is.status == SAID_CARPLAY && full == PLACE_FULL;
    if (phase == WAITING && (regular || returning) &&
        now - changed > (regular || stock_stream || refresh ? 500u : 3000u)) {
      known_small = stock_stream;
      joining = !tries && is.status == SAID_CARPLAY && is.stream && is.owner == OWNER_PHONE;
      stock_stream = refresh = 0;
      if (tries++ >= 3 || !take()) { LOGE("[car] given up after %u tries", tries); int how = tries > 3 ? LIVE_NO_PICTURE : LIVE_NO_ANSWER; wanted = 0; end_live(how); continue; }
      before_draw = screen_drawn;
      since = decoded_at = GetTickCount(); decoded = buffered_at_take = video_pictures; need_key = 1; lost = 0; given = count.pictures;
      continue;
    }
    read_ring(now);
    if (phase != OURS) continue;
    speed(now);

    /* A running factory stream may only send delta frames. Once back in
     * fullscreen, ask once for a fresh start instead of timing out twice.
     * Keep the normal initial menu wait and defer to all system views. */
    if (joining && need_key && now - since > 500 && count.pictures - given >= 8 &&
        is.owner == OWNER_PHONE && is.stream && word(build->status) == SAID_CARPLAY) {
      joining = 0;
      refresh = 1;
      LOG("[car] refreshing factory stream for a key picture");
      give_back(known_small);
      changed = now;
      continue;
    }
    if (!need_key) joining = 0;

    if (recovering && !need_key && carplay_live == LIVE_YES && screen_drawn != before_draw) {
      recovering = 0;
      LOG("[return] fresh picture %dx%d after %u ms", carplay_w, carplay_h, now - since);
    }
    if (recovering && !retried && full && wanted && is.status == said && is.owner == OWNER_PHONE &&
        (now - since > 4500 || (need_key && now - since > 1500 && count.pictures - given > 20))) {
      retried = 1;
      LOG("[return] retry once");
      give_back(0); changed = now; carplay_w = 0; carplay_live = LIVE_ASKED; need_key = 1;
      continue;
    }
    if (recovering && retried && now - since > 6500) {
      LOG("[return] no new picture");
      wanted = 0; end_live(LIVE_NO_PICTURE); continue;
    }
    /* A first picture can arrive between menu checks. Place the input area
     * before the page accepts taps, while leaving touch enablement and
     * recovery from a system view on their normal status checks. */
    u32 pictures = video_pictures;
    int fresh = !need_key && carplay_w && pictures != decoded;
    int first = fresh && carplay_live != LIVE_YES && full == PLACE_FULL && !recovering;
    if (carplay_w && (looked == now ||
        (first && is.input && !__atomic_load_n(&touches_paused, __ATOMIC_ACQUIRE) &&
         word(build->status) == said && word(build->input) == is.input))) {
      const u32 a[4] = { (u32)carplay_x, (u32)carplay_y, (u32)carplay_w, (u32)carplay_h };
      place_touches(a);
      if (looked == now && is.input && !word(is.input + 0x38)) poke_word(is.input + 0x38, 1);
    }
    if (fresh) {
      decoded = pictures; decoded_at = now; given = count.pictures;
      carplay_live = LIVE_YES;
      if (now - since > 20000) tries = 0;
    }
    if (now - reported > (now - since < 20000 ? 1000u : 10000u)) {
      reported = now;
      LOGD("[ring] %u pictures, %u kB, the largest %u; decoded %u, drawn %u; used %u, %u kept from the unit's player; %u MB free", count.pictures, count.bytes >> 10, count.most, video_pictures, screen_drawn, ring->used, gate.hidden, free_memory());
    }
    if (video_failed) { wanted = 0; end_live(LIVE_NO_DECODER); continue; }
    if (is.owner == OWNER_CAR && decoded_at != since && now - since > 1500) { LOG("[car] the phone has given the screen back"); wanted = 0; end_live(LIVE_NO); continue; }
    /* it begins anew where a key picture is needed: the phone sends one only at the start */
    const char *why = lost ? "a piece is missing" : decoded_at != since && !is.stream && is.owner == OWNER_PHONE ? "the stream has ended, though nobody else wants the screen" : decoded_at == since && now - since > 12000 ? "no picture came" : count.pictures - given > 20 && now - decoded_at > 3000 ? "pictures come, but none can be decoded" : 0;
    if (why) {
      LOGE("[car] once more: %s; the last picture came %u ms ago, %u MB free", why, now - came, free_memory());
      if (count.pictures - given > 20 && now - decoded_at > 3000) video_sorted = 1;      /* perhaps it is that */
      give_back(0); changed = now; carplay_w = 0; carplay_live = LIVE_ASKED;
    }
  }
  return 0;
}

/* ---- fingers. DiPO.exe gets all touches itself, keeps the last 60 of them, and passes on those of one finger: which, the menu tells it, by the
 * number of the finger and the time from when it counts. We take both from what it keeps. ---- */
typedef struct { u32 finger, time, down, x, y; } touch;

/* IPILib needs its one IPI_ExternalInterface in the process and does not look whether it is there; without it the program ends at the first tap. */
static int (*finger_call(void))(BYTE, const u32 *, u32)
{
  static u32 room[512];                                /* 0x600 bytes are enough for it */
  static HANDLE ipi;
  if (!ipi) ipi = dll_load("IPILib.dll");
  void *(*have)(void) = dll_function(ipi, "?GetInstance@IPI_ExternalInterface@@KAPAV1@XZ");
  void (*make)(void *) = dll_function(ipi, "??_FIPI_ExternalInterface@@QAAXXZ");
  int (*name)(BYTE, const u32 *, u32) = dll_function(ipi, "?NotifyTouchEvent@IPI_DiPO@@SA?AW4IPI_RESULT@@EPAKK@Z");
  if (!have || !make || !name) return 0;
  log_sync();
  if (!have()) make(room);
  LOG("[touch] IPILib's object: %x", (u32)have());
  return have() ? name : 0;
}

/* The times are the lowest 16 bits of the unit's clock and begin anew every 65.5 seconds: here they are made whole. Compared as they
 * are, no touch arrives any more after that. */
static u32 whole(u32 time) { u32 now = GetTickCount() + 1000; return now - (u16)(now - time); }
static int apart(u32 a, u32 b) { int d = (int)(a - b); return d < 0 ? -d : d; }

/* Publish the timestamp and point together so a later press cannot inherit the
 * previous one's samples. Screen coordinates fit in two bytes at 4 px precision.
 * Keep these values in memory only. A zero word means no pending press. */
static u32 pending_press;
void carplay_press_at(u32 point)
{
  u32 x = point & 1023, y = point >> 10;
  if (point != 1 && (x >= 768 || y >= 1024)) return;
  u32 cell = point == 1 ? 0xffff : (x >> 2) | ((y >> 2) << 8);
  __atomic_store_n(&pending_press, (cell << 16) | (u16)GetTickCount(), __ATOMIC_RELEASE);
}

static int consume_press(u32 press)
{
  return !press || __atomic_compare_exchange_n(&pending_press, &press, 0, 0, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE);
}

static int matches_press(u32 press, const touch *f)
{
  int gap = (int)(u16)(f->time - press);
  if (gap > 32767) gap -= 65536;
  if (gap < -96 || gap > 120) return 0;
  if ((press >> 16) == 0xffff) return 1;               /* original Core API has no position */
  u32 x = ((press >> 16) & 255) * 4 + 2, y = (press >> 24) * 4 + 2;
  return f->x < 768 && f->y < 1024 && apart(f->x, x) <= 24 && apart(f->y, y) <= 24;
}

/* A touch is passed on when the page says that it was pressed. The unit does not tell the page of every swipe, so one that begins on the
 * picture is passed on without that; a tap is not, as it may be meant for something of the unit's over the picture. */
static int corner_release(const touch *sample)
{
  return !sample->down && sample->x == (u32)carplay_x && sample->y == (u32)carplay_y;
}

/* A bezel channel can append a release at the picture origin on every
 * scan. Filter the local snapshot only. Keep the newest contact's own
 * releases (including entry from the top bar), and every other press. */
static int without_bezel(touch *samples, int n)
{
  int active = n - 1;
  while (active >= 0 && !samples[active].down) --active;
  if (active < 0) return 0;
  u32 finger = samples[active].finger;
  int kept = 0;
  for (int i = 0; i < n; ++i) {
    if (samples[i].finger != finger && corner_release(&samples[i])) continue;
    if (kept != i) samples[kept] = samples[i];
    ++kept;
  }
  return kept;
}

static DWORD fingers(void *unused)
{
  static touch t[64];
  int (*name_finger)(BYTE, const u32 *, u32) = 0;
  int named = 0, mode = PLACE_NONE;
  u32 before = 0, named_at = 0, overlap = 0;
  u32 edge_finger = 0, edge_time = 0;
  int edge = 0;
  (void)unused;
  touch_stack(4);
  for (;; Sleep(carplay_live == LIVE_YES ? 8 : 200)) {
    u32 k[4] = { 0 }, thread, now = GetTickCount();
    int n = 0, i, from = -1;
    if (!name_finger && __atomic_load_n(&touch_state, __ATOMIC_ACQUIRE) == TOUCH_CHECK) {
      name_finger = finger_call();
      __atomic_store_n(&touch_state, name_finger ? TOUCH_OK : TOUCH_FAILED, __ATOMIC_RELEASE);
    }
    u32 press = __atomic_load_n(&pending_press, __ATOMIC_ACQUIRE);
    if (__atomic_load_n(&touches_paused, __ATOMIC_ACQUIRE)) {
      mode = PLACE_NONE; edge = overlap = 0; consume_press(press); continue;
    }
    if (full != mode) { edge = overlap = 0; mode = full; consume_press(press); press = 0; before = now | 1; }      /* what was touched in the other place is not for this one */
    if (carplay_live != LIVE_YES || !name_finger) { edge = overlap = 0; consume_press(press); continue; }
    if (full != PLACE_FULL) { consume_press(press); continue; }      /* in the tile a tap is for the page, and a swipe for the unit */
    if (press && (u16)(GetTickCount() - press) > 400) { consume_press(press); continue; }
    thread = word(is.input + 8);
    if (!thread || !peek(thread + 0x100, k, sizeof k)) continue;
    u32 bytes = k[3] - k[2];
    if (!k[2] || k[3] <= k[2] || bytes > sizeof t || bytes % sizeof(touch)) {
      if (k[0]) consume_press(press);
      continue;
    }
    /* A trailing finger from a shared gesture is not a new swipe. Remember
     * only its number while held. Fence off completed overlaps too. */
    if (k[0] || overlap || (!press && bytes > 4 * sizeof(touch))) {
      touch last;
      if (!peek(k[3] - sizeof last, &last, sizeof last)) {
        if (k[0]) consume_press(press);
        continue;
      }
      /* A corner release can also hide a second contact that is still
       * held when the first one lifts. Keep the overlap guard active. */
      if ((k[0] || overlap) && corner_release(&last)) {
        if (!peek(k[2], t, bytes)) { consume_press(press); continue; }
        n = without_bezel(t, (int)(bytes / sizeof(touch)));
        if (n) last = t[n - 1];
      }
      /* Match whole() across the 16-bit rollover, allowing samples
       * stamped just after this poll started. */
      int age = (int)(u16)(now + 1000 - last.time) - 1000;
      if (k[0] || (overlap && last.finger == overlap && age < 300)) {
        before = now | 1;
        overlap = last.down && last.finger != k[0] && age < 300 ? last.finger : 0;
        consume_press(press);
        continue;
      }
      overlap = 0;
      /* The newest point is already too old for an unannounced swipe.
       * Never reuse cached samples for dispatch, even at constant length. */
      if (!press && age > 1500) continue;
    }
    if (!n) {
      if (!peek(k[2], t, bytes)) continue;
      n = without_bezel(t, (int)(bytes / sizeof(touch)));
      if (!n) continue;
    }
    for (i = n - 1; i >= 0 && t[i].finger == t[n - 1].finger && (!before || (int)(whole(t[i].time) - before) > 0); i--) {
      if (t[i].down) from = i; else if (from >= 0) break;      /* the touch before, of the same number */
    }
    if (from >= 0 && (int)(now - whole(t[from].time)) > 1500) from = -1;      /* an old one, that was not for the picture */
    int swipe = 0;
    if (from >= 0 && press && !matches_press(press, &t[from])) continue;
    if (from >= 0 && !press) {
      const touch *f = &t[from];
      /* The unit records points outside the picture as releases at its
       * corner. Keep the origin while the same contact still overlaps
       * the 60-sample history, even after that marker has rolled out.
       * Compare raw times so an unchanged list stays ignored on wrap. */
      if (from > 0) {
        edge = !f[-1].down && f[-1].x == (u32)carplay_x && f[-1].y == (u32)carplay_y &&
               (u16)(f->time - f[-1].time) < 60;
      } else if (edge && (edge_finger != f->finger || (u16)(edge_time - f->time) > 1500)) {
        edge = 0;
      }
      if (edge) {
        edge_finger = f->finger;
        edge_time = t[n - 1].time;
        continue;
      }
      if (now - named_at <= 100) continue;  /* the previous press may still be in flight */
      for (i = from + 1; i < n; i++) if (t[i].down && apart(t[i].x, f->x) + apart(t[i].y, f->y) > 24) swipe = 1;
    }
    if (from < 0 || (!press && !swipe)) continue;
    /* The factory interface selects every retained sample of this finger
     * with a raw time >= the start. Never replay the previous cycle. */
    for (i = 0; i < from; i++)
      if (t[i].finger == t[from].finger && t[i].time >= t[from].time) break;
    if (i < from) { consume_press(press); continue; }
    if (!named) log_sync();
    if (full != PLACE_FULL || carplay_live != LIVE_YES ||
        __atomic_load_n(&touches_paused, __ATOMIC_ACQUIRE) ||
        press != __atomic_load_n(&pending_press, __ATOMIC_ACQUIRE) || !consume_press(press)) continue;
    edge = 0; before = whole(t[n - 1].time); named_at = now; named = 1;
    /* shortcut: of a touch during which the 16 bits begin anew, what came after that and before this call is left out; matters once in thousands */
    int e = name_finger(1, &t[from].finger, t[from].time);
    LOGD("[touch] delivered %d, %d kept%s", e, n, swipe ? ", swipe" : "");
  }
  return 0;
}

void carplay_start(void) { pieces_init(); map_remembered(); first_size(); thread_start("carplay", worker, 0, 128 * 1024, 249); thread_start("fingers", fingers, 0, 0, 249); }
void carplay_resize(void) { __atomic_store_n(&retry_size, 1, __ATOMIC_RELAXED); }
void carplay_show(int on)
{
  if (!on) cancel_camera();
  if (on && carplay_live < 0) carplay_live = LIVE_NO;
  wanted = on;
}
void carplay_on(int place)
{
  /* A transient full layout under the camera does not complete Home. */
  if (place == PLACE_NONE) cancel_camera();
  full = place;
}
void carplay_press(void) { carplay_press_at(1); }
void carplay_end(void)
{
  display_show(0);                                     /* the driver display is the car's again */
  ending = 1;
  usb_idle_sample(0);
  /* Allow the display worker its two-second reply timeout plus cleanup.
   * Normal exits still return as soon as both displays are released. */
  for (int i = 0; i < 250 && (ending != 2 || display_state > 0); i++) Sleep(20);
  screen_end();
  video_closed(); map_closed();                        /* not before the car's decoder is free again */
}
