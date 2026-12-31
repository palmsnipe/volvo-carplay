// Modified by palmsnipe for Northline 0.4.38 on 2026-12-31. See NOTICE.txt.
/* shell.cpp - the app's dealings with the unit's HMI: where on the screen it may draw, and when. Also what goes
 * between the page (qml/) and the rest: the buttons, and how things stand.
 *
 * From SPAppstore, view/shell.cpp, by way of SensusAuto and SensusMirror. The sequence follows sls13n's sensus-sdk.
 *
 * Built with ihu/toolchain.py and no Qt headers, so the object that receives Qt signals has its
 * meta-object written out by hand below (what moc would generate for a class with a signal and seven slots). */
#include "benchmark.h"
#include "view.h"

/* ---- meta-object of ViewShell ------------------------------------------------ */

static const struct {
  QByteArrayData data[10];
  char chars[71];
} shell_strings = {
  { /* offset = where the text starts, counted from its own entry */
    { -1, 9, 0, 10 * 16 - 0 * 16 + 0 },       /* 0 "ViewShell" */
    { -1, 6, 0, 10 * 16 - 1 * 16 + 10 },      /* 1 "onWill" */
    { -1, 0, 0, 10 * 16 - 2 * 16 + 17 },      /* 2 "" */
    { -1, 5, 0, 10 * 16 - 3 * 16 + 18 },      /* 3 "onDid" */
    { -1, 7, 0, 10 * 16 - 4 * 16 + 24 },      /* 4 "onFrame" */
    { -1, 6, 0, 10 * 16 - 5 * 16 + 32 },      /* 5 "onFull" */
    { -1, 9, 0, 10 * 16 - 6 * 16 + 39 },      /* 6 "onCommand" */
    { -1, 6, 0, 10 * 16 - 7 * 16 + 49 },      /* 7 "onDraw" */
    { -1, 4, 0, 10 * 16 - 8 * 16 + 56 },      /* 8 "came" */
    { -1, 9, 0, 10 * 16 - 9 * 16 + 61 },      /* 9 "onPicture" */
  },
  "ViewShell\0onWill\0\0onDid\0onFrame\0onFull\0onCommand\0onDraw\0came\0onPicture"
};

static const unsigned shell_data[] = {
  7,        /* revision */
  0,        /* class name */
  0, 0,     /* class info */
  8, 14,    /* methods: count, offset */
  0, 0,     /* properties */
  0, 0,     /* enums */
  0, 0,     /* constructors */
  0,        /* flags */
  1,        /* signal count */
  /* the signal, which has to be first: name, argc, parameters, tag, flags (public signal) */
  8, 0, 54, 2, 0x06,
  /* slots: the same, flags (public slot) */
  1, 0, 55, 2, 0x0a,
  3, 0, 56, 2, 0x0a,
  4, 0, 57, 2, 0x0a,
  5, 0, 58, 2, 0x0a,
  6, 0, 59, 2, 0x0a,
  7, 0, 60, 2, 0x0a,
  9, 0, 61, 2, 0x0a,
  /* parameters: return type only (QMetaType::Void) */
  43, 43, 43, 43, 43, 43, 43, 43,
  0
};

extern "C" int carplay_allow_full_request(void);
extern "C" void carplay_preview_closing(int closing);
extern "C" void carplay_press_at(unsigned point);
extern "C" int carplay_camera_ready(void);
extern "C" int carplay_camera_consume(void);
class ViewShell;
static void shell_static_metacall(QObject *o, QMetaObject::Call c, int id, void **a);
static QMetaObject shell_meta = { { 0 /* QObject's, set at start */, &shell_strings, shell_data, shell_static_metacall, 0, 0 } };

/* ---- the collapsed tile ----------------------------------------------------------- */

/* What the home screen shows while the app's tile is collapsed, or another app is in it, is what the app itself
 * registers: a name and a picture (QIVIBuiltInSystemUI::registerAppDescriptions). The manifest's icons are for the
 * menu. The unit draws the last description over the open app too, so there it has to be empty. (As in sls13n's
 * sensus-capture, MIT licence, whose tile shows both on a car.)
 * The three strings are passed as addresses, and the function called destroys them. Each text has room for 63 bytes. */
typedef void (*register_fn)(void *ui, void *name, void *spoken, void *picture, int slider, unsigned, unsigned, unsigned, int);
static register_fn register_app;
static wchar_t tile_picture[320];

static void put_text(void *at, const wchar_t *s) { new (at) QString(QString::fromWCharArray((const ushort_t *)s, (int)ihu_wcslen(s))); }

static void describe(QIVIBuiltInSystemUI *ui, bool collapsed)
{
  void *text[3];
  if (!register_app) return;
  put_text(&text[0], collapsed ? L"" APP_NAME : L"");
  put_text(&text[1], L"");
  put_text(&text[2], collapsed ? tile_picture : L"");
  register_app(ui, &text[0], &text[1], &text[2], 0, 0, 0, 0, 0);
  LOG("[view] tile: %s", collapsed ? "name and picture given" : "cleared, the app is open");
}

static bool same(const char *a, const char *b) { while (*a && *a == *b) a++, b++; return *a == *b; }

/* Without anti-aliasing the unit has much less to draw. All apps so far have it on, so it may be that no window comes up without. Hence the
 * mark data\\plain-try, made when the window is first shown and gone with the first frame: a start that finds it has anti-aliasing on again,
 * and leaves the mark for all that follow. */
static bool plain;
static wchar_t plain_mark[300];
bool shell_plain()
{
  wsprintfW(plain_mark, L"%splain-try", g_data);
  plain = GetFileAttributesW(plain_mark) == 0xFFFFFFFFu;
  LOG("[view] anti-aliasing: %s", plain ? "off" : "on, as nothing was drawn without it");
  return plain;
}

/* ---- the handshake --------------------------------------------------------------- */

class ViewShell : public QObject {
public:
  QQuickView *const view;

  ViewShell(QQuickView *v, QIVIBuiltInSystemUI *ui)
    : QObject(0), view(v), sysui(ui), timer(0), ticks(0), changing(false), allowed(false), loaded(false), frames(0), blank(0), beat(0),
      described(0), beats(0), seen(0), shown(0), last() {}

  const QMetaObject *metaObject() const override { return &shell_meta; }
  void *qt_metacast(const char *name) override { return name && same(name, "ViewShell") ? this : QObject::qt_metacast(name); }
  int qt_metacall(QMetaObject::Call c, int id, void **a) override
  {
    id = QObject::qt_metacall(c, id, a);
    if (id < 0) return id;
    if (c == QMetaObject::InvokeMetaMethod) {
      if (id < 8) shell_static_metacall(this, c, id, a);
      id -= 8;
    }
    return id;
  }

  QObject *root() { return reinterpret_cast<QObject *>(view->rootObject()); }
  void set(const char *name, int v) { if (root()) root()->setProperty(name, QVariant(v)); }
  /* The HMI is about to change this app's place, or the user has begun to swipe to another pane: say "go
   * ahead" and stay on the screen, as Volvo's own apps do. onDid says how it ended. */
  void onWill()
  {
    LOG("[view] notifyWillSetWidgetState");
    changing = true;
    set("transitioning", 1);
    stalledSamples = 0;
    /* Some layouts already report a closing tile here. Let the worker
     * undo a provisional size before a phone connects during the change.
     * Do not move the view or interrupt an established session. */
    if (last.layoutState == 3 && sysui->getWidgetAttribute().layoutState == 2)
      carplay_preview_closing(1);
    described = 0;                                     /* given anew after every change, as the unit may have shown another app */
    watch();
    sysui->reportWillSetWidgetStateCompleted(QIVIBuiltInSystemUI::PausingResultNoCapture);
  }

  /* the change is done: take the new place and report at once */
  void onDid()
  {
    LOG("[view] notifyDidSetWidgetState");
    changing = false;
    applyLayout();
    carplay_preview_closing(0);
    sysui->reportDidSetWidgetStateCompleted(QIVIBuiltInSystemUI::DrawingResultFirstDrawCompleted);
    if (!changing) set("transitioning", 0);
    watch();
  }

  /* A picture of the phone has been decoded: reason to draw the window again. In the window's thread. The mark goes first, so that a
   * picture which comes during this gives a signal of its own. */
  void onPicture()
  {
    // A delivered signal permits recovery of a later, separate stall.
    if (retriedNotice) retriedNotice = false;
    if (stalledSamples) stalledSamples = 0;
    updatePicture();
  }

  void updatePicture()
  {
    __atomic_store_n(&coming, 0, __ATOMIC_SEQ_CST);
    if (shown && allowed && seen != video_pictures) { seen = video_pictures; view->quickWindow()->update(); }
  }

  /* On the decoder's thread. One signal at a time is on its way: where the window is slower than the phone, it draws the newest picture. */
  void came() { if (!__atomic_exchange_n(&coming, 1, __ATOMIC_SEQ_CST)) QMetaObject::activate(this, &shell_meta, 0, 0); }

  void onFrame() {
    screen_swapped();
    __atomic_add_fetch(&frames, 1u, __ATOMIC_RELAXED);
  }
  unsigned frameCount() const { return __atomic_load_n(&frames, __ATOMIC_RELAXED); }

  void reportFirstFrame()
  {
    if (!firstReported && frameCount()) {
      firstReported = true;
      LOG("[view] first frame drawn");
      if (plain) DeleteFileW(plain_mark);
    }
  }

  void onFull()
  {
    if (!sysui || changing) return;
    // A late tap can outlive the layout watch. Read the current tile before
    // asking, then watch for a grant even if no widget signal follows.
    applyLayout();
    if (changing || !allowed || last.layoutState != 3 || last.width <= 0 || last.height <= 0) return;
    if (!carplay_allow_full_request()) return;           /* opening timer or tile tap underneath a camera */
    LOG("[view] full screen asked for");
    sysui->requestFullScreenView();
    watch();
  }

  void resumeAfterCamera()
  {
    if (!sysui || changing || !carplay_camera_ready()) return;
    /* A long camera session can outlast the normal six-second layout watch.
     * Refresh before deciding and let a Home transition settle. Never raise
     * a closed app, retry a declined request or force a window activation. */
    applyLayout();
    if (changing || !carplay_camera_consume()) return;
    if (!allowed || !shown || carplay_link != LINK_PHONE || carplay_live != LIVE_YES ||
        carplay_w != FULL_W || carplay_h != FULL_H) return;
    if (last.layoutState == 4) {
      view->quickWindow()->update();
    } else if (last.layoutState == 3 && last.width > 0 && last.height > 0) {
      LOG("[view] system view ended, video resumed in tile: requesting full view once");
      sysui->requestFullScreenView();
      watch();                                         /* a grant may also arrive without a widget signal */
    }
  }

  /* command(int what, int value) of main.qml */
  void onCommand(void **a)
  {
    if (!loaded || recoveryPage || !a || !a[1] || !a[2]) return;
    int what = *(int *)a[1], v = *(int *)a[2];
    if (what != 3) LOG("[view] command %d, %d", what, v);
    if (what == 1) carplay_resize();
    else if (what == 2) carplay_show(v);
    else if (what == 3) carplay_press_at((unsigned)v);
    else if (what == 4) dim_map(v);
    else if (what == 5) dim_way(v);
    else if (what == 7) bench_command(v);
    else if (what == 6) { showRate = v != 0; updateBadge(); }
  }

  /* the QML is there: show the window if the unit already gave the app its place */
  void start(bool recovery)
  {
    recoveryPage = recovery;
    // A widget signal during setSource could have cached bounds without a root.
    if (sysui) last = SystemUI_LayoutInfo();
    loaded = true;
    startBeat();
    if (!beat) LOG("[view] fast timer unavailable, using the layout timer");
    applyLayout();
    watch();
  }

  /* The window covers the whole screen and stays there; the app moves inside it (qml/main.qml). */
  void applyLayout()
  {
    if (!sysui) return;
    SystemUI_LayoutInfo l = sysui->getWidgetAttribute();
    int now = l.layoutState == 2 ? 1 : 2;
    if (described != now) { described = now; describe(sysui, now == 1); }
    if (changing && l.layoutState != 3 && l.layoutState != 4) return;      /* on its way out: as it is until onDid */
    if (l.x != last.x || l.y != last.y || l.width != last.width || l.height != last.height || l.secondaryY != last.secondaryY || l.layoutState != last.layoutState) {
      last = l;
      LOG("[view] layout x=%d y=%d w=%d h=%d free from %d,%d state=%u", l.x, l.y, l.width, l.height, l.secondaryX, l.secondaryY, l.layoutState);
      place(l);
    }
    render(l.layoutState == 3 || l.layoutState == 4);    /* on the home screen, full screen */
  }

  /* Where the part of the tile begins in which touches are the app's. The unit takes those in the strip above, but shows what is drawn there. */
  static int tile_top(const SystemUI_LayoutInfo &l) { return l.layoutState == 3 && l.secondaryY > l.y && l.secondaryY < l.y + l.height - 100 ? l.secondaryY : l.y; }

  void place(const SystemUI_LayoutInfo &l)
  {
    int top = tile_top(l);
    set("safeX", l.x); set("safeY", l.y); set("safeWidth", l.width); set("safeHeight", l.height); set("freeY", top); set("layoutState", (int)l.layoutState);
    show();
  }

  bool open() { return last.layoutState == 3 || last.layoutState == 4; }

  /* the phone's picture: in its own size in full view; in the tile on the home screen its lower part, as wide as that: there are the dock, and in a
   * map the car and the time of arrival. The iPhone has only one
   * size for each connection, and the car's CarPlay program cannot tell it another one meanwhile */
  // Northline samples only fresh center-display frames. No extra drawing when off.
  bool showRate = false, badge = false;
  unsigned rateAt = 0, rateStart = 0;
  void updateBadge()
  {
    bool active = (showRate || bench_state() == 2) && allowed && shown && last.layoutState == 4 && carplay_h == FULL_H;
    if (active == badge) return;
    badge = active;
    screen_hole(FULL_X + FULL_W - 48, FULL_Y + 48, active ? 38 : 0);
    rateAt = GetTickCount();
    rateStart = screen_drawn;
    set("drawRate", -1);
  }

  void show()
  {
    if (!loaded || recoveryPage) return;                // leave video and touch with the factory player
    bool full = last.layoutState == 4;
    bool there = carplay_place(full ? PLACE_FULL : open() ? PLACE_TILE : PLACE_NONE, last.x, last.y, last.width, last.height);
    shown = there ? carplay_w * 4096 + carplay_h : 0;
    updateBadge();
    set("live", carplay_live); set("pictureHeight", shown ? carplay_h : 0);
    view->quickWindow()->update();
  }

protected:
  /* right after a change the unit may not have settled the place yet: ask again for six seconds */
  void timerEvent(QTimerEvent *e) override
  {
    if (beat && e->timerId() == beat) { onBeat(); return; }
    if (!timer || e->timerId() != timer) return;
    // Retry once on the first watch tick, then only on layout changes.
    // While Qt refuses fast timers the watch can still drive status and video.
    if (ticks == 24 && allowed && slowBeat) changeBeat(false);
    if (loaded && !beat) {
      if (ticks == 24) startBeat();
      if (!beat) onBeat();
    }
    if (!ticks) {
      if (beat) { killTimer(timer); timer = 0; }
      return;
    }
    applyLayout();
    /* shown for two seconds and nothing drawn: the window is hidden and shown again, which brought the first frame of SPAppstore's early versions */
    if (allowed && !frameCount() && ++blank % 8 == 0) {
      LOG("[view] no frame drawn yet: the window is shown again");
      view->window()->hide();
      view->window()->show();
      view->window()->requestActivate();
      if (blank < 40) ticks = 24;
    }
    if (--ticks <= 0 && timer && beat) {
      killTimer(timer);
      timer = 0;
      if (!allowed && !changing && last.layoutState == 2) changeBeat(true);
      LOG("[view] settled: state %u, %u frames drawn", last.layoutState, frameCount());
    }
  }

private:
  /* a hundred times a second: whether what is shown has changed. Five times a second: how things stand. The phone's
   * pictures do not wait for this: see onPicture */
  // These properties are controlled only by the core. Avoid allocating Qt values
  // and waking up the page for the same state over and over, including when hidden.
  int published[12] = {-99, -99, -99, -99, -99, -99, -99, -99, -99, -99, -99, -99};
  void publish(int i, const char *key, int v)
  {
    if (v != published[i] && root()) {
      published[i] = v;
      set(key, v);
    }
  }

  // The decoder coalesces notifications while one is queued. If Qt drops
  // that event, no later frame can wake the window. Sample on the existing
  // status tick. Recover only when decoding keeps progressing, no fresh
  // picture is drawn and the same notification has remained outstanding.
  unsigned watchedPictures = 0, watchedDraws = 0, stalledSamples = 0;
  bool retriedNotice = false;
  void checkPictureNotice()
  {
    if (!shown || !allowed || changing || last.layoutState != 4 ||
        carplay_lent == 1 || carplay_link != LINK_PHONE || carplay_live != LIVE_YES ||
        !video_came || retriedNotice || !__atomic_load_n(&coming, __ATOMIC_SEQ_CST)) {
      if (stalledSamples) stalledSamples = 0;
      return;
    }
    unsigned pictures = video_pictures, draws = screen_drawn;
    bool progress = pictures != watchedPictures && draws == watchedDraws;
    watchedPictures = pictures;
    watchedDraws = draws;
    if (!progress || seen == pictures) {
      stalledSamples = 0;
      return;
    }
    // Nine consecutive samples span about 1.6 s (2 s on the slow timer).
    // Clear the pending flag once. A delayed signal is harmless because
    // updatePicture checks the picture number. Never request a layout here.
    if (++stalledSamples < 9) return;
    stalledSamples = 0;
    // SysUI may have left fullscreen without notifying us. Never move or
    // raise the window in response to a stall.
    if (sysui) {
      SystemUI_LayoutInfo current = sysui->getWidgetAttribute();
      if (current.layoutState != 4 || current.x != last.x || current.y != last.y ||
          current.width != last.width || current.height != last.height) return;
    }
    if (changing || carplay_lent == 1 || carplay_live != LIVE_YES || screen_drawn != draws) return;
    retriedNotice = true;
    LOG("[view] stalled picture notification, requesting one redraw");
    updatePicture();
  }

  // A wired connection can change the waiting page without a widget
  // signal after the initial layout watch. Check before notifying QML,
  // then briefly on existing status ticks. Never reopen a hidden page.
  int plugChecks = 0;
  void checkPlugLayout(int link)
  {
    bool arrival = link == LINK_PHONE && published[0] == LINK_READY;
    if (!arrival && !plugChecks) return;
    if (link != LINK_PHONE || !allowed || changing || carplay_lent == 1) {
      if (plugChecks) plugChecks = 0;
      return;
    }
    if (arrival) plugChecks = 5;                       // five more status ticks, normally one second
    else --plugChecks;
    if (arrival || !ticks) applyLayout();              // during follow-up the normal watch can cover this
  }

  void onBeat()
  {
    reportFirstFrame();
    if (recoveryPage) return;
    if (beat && !slowBeat && !shown && carplay_live != LIVE_YES && beats % 20) { ++beats; return; }
    if (shown != (open() && carplay_live == LIVE_YES ? carplay_w * 4096 + carplay_h : 0)) show();
    if (!video_came) onPicture();                      /* only where its signal could not be connected */
    if (beat && !slowBeat && beats++ % 20) return;
    int link = carplay_link;
    checkPlugLayout(link);
    resumeAfterCamera();
    checkPictureNotice();
    bench_tick(allowed && shown && last.layoutState == 4);
    if (published[7] != bench_state()) updateBadge();
    publish(11, "mapResult", dim_report());
    publish(10, "usbState", usb_result());
    publish(6, "lent", carplay_lent);
    publish(7, "testState", bench_state());
    publish(8, "testSeconds", bench_seconds());
    publish(9, "testRate", bench_fps());
    if (badge) {
      unsigned now = GetTickCount(), dt = now - rateAt;
      if (dt >= 1000) {
        unsigned drawn = screen_drawn;
        set("drawRate", dt > 3000 ? -1 : (int)(((drawn - rateStart) * 1000u + dt / 2) / dt));
        rateStart = drawn;
        rateAt = now;
      }
    }
    publish(0, "car", link); publish(1, "size", carplay_size); set("live", carplay_live);
    publish(2, "dim", dim_state); publish(3, "dimRate", dim_rate); publish(4, "dimChip", dim_chip); publish(5, "route", carplay_route);
  }

  // After the layout watch settles, a collapsed page only needs status
  // updates. Keep the current timer until Qt accepts its replacement.
  bool slowBeat = false;
  void changeBeat(bool slow)
  {
    if (!beat || slow == slowBeat) return;
    int replacement = startTimer(slow ? 200 : 10, Qt::CoarseTimer);
    if (replacement <= 0) return;
    killTimer(beat);
    beat = replacement;
    slowBeat = slow;
    beats = 0;
  }

  void startBeat()
  {
    beat = startTimer(10, Qt::CoarseTimer);
    if (beat <= 0) beat = 0;
  }

  void watch()
  {
    ticks = 24;
    if (!timer) {
      timer = startTimer(250, Qt::CoarseTimer);
      if (timer <= 0) {
        timer = 0;
        if (loaded && !beat) startBeat();
      }
    }
  }

  void render(bool on)
  {
    if (on == allowed || (on && !loaded)) return;
    allowed = on;
    if (on && slowBeat) changeBeat(false);
    stalledSamples = 0;
    updateBadge();
    LOG("[view] window %s", on ? "shown" : "hidden");
    if (!on) { view->window()->hide(); return; }
    if (plain && !frameCount()) {
      HANDLE h = CreateFileW(plain_mark, GENERIC_WRITE, 0, 0, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0);
      if (h != INVALID_HANDLE_VALUE) CloseHandle(h);
    }
    view->window()->show();
    view->window()->requestActivate();
  }

  QIVIBuiltInSystemUI *sysui;
  int timer, ticks;
  bool changing, allowed, loaded;
  bool recoveryPage = false;
  bool firstReported = false;
  unsigned frames, blank;
  int beat;                                            /* the timer of onBeat */
  int described;                                       /* the tile: 0 to be given, 1 name and picture, 2 empty */
  unsigned beats, seen;
  int coming = 0;                                      /* 1: the signal of a new picture is on its way to onPicture */
  int shown;                                           /* the size of the picture that is on the screen, 0: none */
  SystemUI_LayoutInfo last;
};

static void shell_static_metacall(QObject *o, QMetaObject::Call c, int id, void **a)
{
  ViewShell *s = static_cast<ViewShell *>(o);
  if (c != QMetaObject::InvokeMetaMethod) return;
  if (id == 1) s->onWill();
  else if (id == 2) s->onDid();
  else if (id == 3) s->onFrame();
  else if (id == 4) s->onFull();
  else if (id == 5) s->onCommand(a);
  else if (id == 6) screen_draw();                     /* on Qt's drawing thread: touches nothing of the object */
  else if (id == 7) s->onPicture();
  else if (id == 0) QMetaObject::activate(o, &shell_meta, 0, 0);
}

static ViewShell *the_shell;
static void picture_came() { the_shell->came(); }

static bool link_signal(QObject *sender, const char *signal, QObject *receiver, const char *slot, const char *what, Qt::ConnectionType how = Qt::AutoConnection)
{
  /* "2" and "1" are what Qt's SIGNAL() and SLOT() macros put in front */
  QMetaObject::Connection c = QObject::connect(sender, signal, receiver, slot, how);
  LOG("[view] connect %s: %s", what, c.d_ptr ? "ok" : "FAILED");
  return c.d_ptr != 0;
}

/* ---- IVIExtension.dll, loaded while running ------------------------------------------ */

struct LateImport { void **slot; const char *name; };
extern "C" LateImport late_IVIExtension[];                /* made by ihu/toolchain.py from qt.imports */

static bool load_ivi()
{
  HANDLE m = LoadLibraryW(L"IVIExtension.dll");
  if (!m) { LOG("[view] IVIExtension.dll cannot be loaded, error %u", GetLastError()); return false; }
  for (LateImport *f = late_IVIExtension; f->slot; f++) {
    wchar_t w[200];
    int i = 0;
    for (; f->name[i] && i < 199; i++) w[i] = (wchar_t)f->name[i];
    w[i] = 0;
    *f->slot = GetProcAddressW(m, w);
    if (!*f->slot) { LOG("[view] IVIExtension.dll has no %s", f->name); return false; }
  }
  register_app = (register_fn)GetProcAddressW(m, L"?registerAppDescriptions@QIVIBuiltInSystemUI@@QAAXVQString@@00W4SliderType@1@III_N@Z");
  if (!register_app) LOG("[view] IVIExtension.dll cannot register a name for the tile");
  wsprintfW(tile_picture, L"%sapp\\tile_icon.png", g_base);
  LOG("[view] IVIExtension.dll loaded");
  return true;
}

/* ---- setting it up ------------------------------------------------------------------- */

ViewShell *shell_start(QQuickView *view)
{
  QIVIBuiltInSystemUI *sysui = load_ivi() ? new (ihu_alloc(1024)) QIVIBuiltInSystemUI() : 0;
  shell_meta.d.superdata = qobject_meta_import;
  ViewShell *shell = new (ihu_alloc(sizeof(ViewShell) + 64)) ViewShell(view, sysui);
  the_shell = shell;
  if (!sysui) return 0;
  if (link_signal(shell, "2came()", shell, "1onPicture()", "a new picture", Qt::QueuedConnection)) video_came = picture_came;      /* queued: from the decoder's thread to the window's */
  link_signal(view->object(), "2frameSwapped()", shell, "1onFrame()", "frameSwapped");
  if (screen_start()) link_signal(view->object(), "2afterRendering()", shell, "1onDraw()", "afterRendering", Qt::DirectConnection);
  {
    bool will = link_signal(sysui->object(), "2notifyWillSetWidgetState()", shell, "1onWill()", "notifyWillSetWidgetState");
    bool did = link_signal(sysui->object(), "2notifyDidSetWidgetState()", shell, "1onDid()", "notifyDidSetWidgetState");
    if (!will || !did) return 0;
    SystemUI_StartUpInfo st = sysui->requestGetStartUpInformation();
    LOG("[view] start-up info: resume=%u category=%u audio=%u", st.isResume, st.appCategory, st.audioPriority);
    sysui->requestSwitchImageOperationOnTile(true);
  }
  return shell;
}

/* A frame may have swapped just before exec() returned, before the next timer. */
void shell_check_frame(ViewShell *shell) { if (shell) shell->reportFirstFrame(); }

bool shell_qml_loaded(ViewShell *shell, bool recovery)
{
  if (!shell) {
    LOG("[view] missing system UI or layout signals, keeping the window hidden");
    return false;
  }
  QObject *root = reinterpret_cast<QObject *>(shell->view->rootObject());
  if (!root) {
    LOG("[view] Recovery.qml failed, keeping the window hidden");
    return false;
  }
  if (recovery) {
    LOG("[view] Recovery.qml loaded");
    shell->start(true);
    return false;
  }
  if (!link_signal(root, "2fullScreenAsked()", shell, "1onFull()", "fullScreenAsked") ||
      !link_signal(root, "2command(int,int)", shell, "1onCommand()", "command")) {
    LOG("[view] incomplete page controls, keeping the window hidden");
    return false;
  }
  // Only a working page with both layout callbacks may start projection.
  carplay_start();
  shell->start(false);
  return true;
}
