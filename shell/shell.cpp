// Modified by palmsnipe for Northline on 2026-12-27. See NOTICE.txt and README.md.
/* shell.cpp - the app's dealings with the unit's HMI: where on the screen it may draw, and when. Also what goes
 * between the page (qml/) and the rest: the buttons, and how things stand.
 *
 * From SPAppstore, view/shell.cpp, by way of SensusAuto and SensusMirror. The sequence follows sls13n's sensus-sdk.
 *
 * Built with ihu/toolchain.py and no Qt headers, so the object that receives Qt signals has its
 * meta-object written out by hand below (what moc would generate for a class with a signal and seven slots). */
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
    sysui->reportDidSetWidgetStateCompleted(QIVIBuiltInSystemUI::DrawingResultFirstDrawCompleted);
    watch();
  }

  /* Both paths run on the GUI thread. Request once per published picture,
   * even if a queued notification arrives after the timer. */
  void requestLatest(bool fromTimer)
  {
    if (!shown || !allowed) return;
    unsigned generation = video_buffered();
    if (seen != generation) {
      seen = generation;
      ++pictureRequests;
      if (fromTimer) ++rescued;
      screen_requested();
      view->quickWindow()->update();
    }
  }

  void onPicture()
  {
    unsigned sent = __atomic_exchange_n(&coming, 0u, __ATOMIC_ACQ_REL);
    if (sent && counting) {
      unsigned delay = GetTickCount() - sent;
      if (delay < 2500) {
        queueTotal += delay; ++queueCount;
        if (delay > queueMax) queueMax = delay;
      }
    }
    requestLatest(false);
  }

  /* Only delivery of the actual signal may clear its pending timestamp. */
  void came() {
    unsigned empty = 0, t = GetTickCount();
    if (__atomic_compare_exchange_n(&coming, &empty, t ? t : 1u, 0, __ATOMIC_RELEASE, __ATOMIC_RELAXED))
      QMetaObject::activate(this, &shell_meta, 0, 0);
  }

  /* Direct on the render thread. Keep the file operation and Qt objects on the GUI thread. */
  void onFrame() {
    screen_swapped();
    __atomic_add_fetch(&frames, 1u, __ATOMIC_RELAXED);
  }
  unsigned frameCount() const { return __atomic_load_n(&frames, __ATOMIC_RELAXED); }

  void onFull()
  {
    LOG("[view] full screen asked for");
    if (sysui) sysui->requestFullScreenView();
  }

  /* command(int what, int value) of main.qml */
  void onCommand(void **a)
  {
    if (!a || !a[1] || !a[2]) return;
    int what = *(int *)a[1], v = *(int *)a[2];
    LOG("[view] command %d, %d", what, v);
    if (what == 1) carplay_resize();
    else if (what == 2) carplay_show(v);
    else if (what == 3) carplay_press();
    else if (what == 4) {
      overlay = v != 0;
      screen_fps_corner(overlay && counting);
    }
  }

  /* the QML is there: show the window if the unit already gave the app its place */
  bool swapConnected = false;
  void start()
  {
    loaded = true;
    /* Opt in only on a page with the badge and a working swap callback. */
    hasCounter = swapConnected && root() && root()->setProperty("inputFps", QVariant(-1))
                 && root()->setProperty("videoFps", QVariant(-1));
    /* The existing GUI timer also covers delayed queued notifications. */
    beat = startTimer(video_came ? 20 : 10, Qt::CoarseTimer);
    if (!sysui) {                                      /* no way to ask the unit: just show it */
      last.x = 10; last.y = 56; last.width = 748; last.height = 856; last.layoutState = 4;
      place(last);
      render(true);
      return;
    }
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
  void show()
  {
    bool full = last.layoutState == 4;
    bool there = carplay_place(full ? PLACE_FULL : open() ? PLACE_TILE : PLACE_NONE, last.x, last.y, last.width, last.height);
    shown = there ? carplay_w * 4096 + carplay_h : 0;
    updateProperty("live", carplay_live, lastLive);
    set("pictureWidth", shown ? carplay_w : 0);
    set("pictureHeight", shown ? carplay_h : 0);
    bool counter = hasCounter && full && there && last.x == FULL_X && last.y == FULL_Y
                   && last.width == FULL_W && last.height == FULL_H && carplay_w == FULL_W && carplay_h == FULL_H;
    if (counter != counting) {
      counting = counter;
      screen_fps_corner(counter && overlay);
      startSample();
    }
    view->quickWindow()->update();
  }

protected:
  /* right after a change the unit may not have settled the place yet: ask again for six seconds */
  void timerEvent(QTimerEvent *e) override
  {
    if (e->timerId() == beat) { onBeat(); return; }
    applyLayout();
    /* shown for two seconds and nothing drawn: the window is hidden and shown again, which brought the first frame of SPAppstore's early versions */
    if (allowed && !frameCount() && ++blank % 8 == 0) {
      LOG("[view] no frame drawn yet: the window is shown again");
      view->window()->hide();
      view->window()->show();
      view->window()->requestActivate();
      if (blank < 40) ticks = 24;
    }
    if (--ticks <= 0 && timer) { killTimer(timer); timer = 0; LOG("[view] settled: state %u, %u frames drawn", last.layoutState, frameCount()); }
  }

private:
  void updateProperty(const char *name, int value, int &saved)
  {
    if (value != saved && root()) { set(name, value); saved = value; }
  }

  static int meanMs(unsigned total, unsigned count)
  {
    return count ? (int)((total + count / 2) / count) : -1;
  }

  /* Read all stages first, then update QML. These are rates over one common
   * interval, not identities of individual frames. GUI requests can coalesce. */
  void readSample(unsigned now, unsigned elapsed)
  {
    static const char *const names[6] = { "inputFps", "decodeFps", "bufferFps", "requestFps", "drawFps", "videoFps" };
    const unsigned totals[6] = { carplay_inputs(), video_decoded(), video_buffered(), pictureRequests,
                                 screen_fresh_draws(), screen_fresh_swaps() };
    unsigned stalls = carplay_queue_stalls();
    screen_timing s;
    screen_read_timing(&s);
    sampleTime = now;
    for (int i = 0; i < 6; ++i) {
      unsigned delta = totals[i] - sampleFrames[i];
      sampleFrames[i] = totals[i];
      int rate = elapsed ? (int)((delta * 1000u + elapsed / 2) / elapsed) : -1;
      updateProperty(names[i], rate, lastFps[i]);
    }
    updateProperty("queueBlocked", elapsed && stalls != sampleStalls, lastBlocked);
    static const char *const timingNames[5] = { "queueMs", "waitMs", "uploadMs", "submitMs", "swapMs" };
    const int ms[5] = { meanMs(queueTotal, queueCount), meanMs(s.wait, s.waits),
                        meanMs(s.upload, s.swaps), meanMs(s.submit, s.swaps), meanMs(s.swap, s.swaps) };
    for (int i = 0; i < 5; ++i)
      updateProperty(timingNames[i], elapsed ? ms[i] : -1, lastMs[i]);
    static const char *const transferNames[5] = { "ageMs", "copyMs", "yMs", "uvMs", "pairCount" };
    const int path[5] = { meanMs(s.age, s.swaps), meanMs(s.copy, s.copies), meanMs(s.y, s.swaps),
                          meanMs(s.uv, s.swaps), s.swaps ? (int)s.pairs : -1 };
    for (int i = 0; i < 5; ++i)
      updateProperty(transferNames[i], elapsed ? path[i] : -1, lastTransfer[i]);
    updateProperty("directFrames", elapsed ? (int)s.direct : 0, lastDirect);
    if (elapsed) {
      LOGD("[transfer] age=%d copy=%d y=%d uv=%d pairs=%d direct=%u packed=%u",
           path[0], path[1], path[2], path[3], path[4], s.direct, s.copies);
      LOGD("[pipeline] span=%u in=%d dec=%d buf=%d ui=%d gl=%d fps=%d stalls=%u timer=%u",
           elapsed, lastFps[0], lastFps[1], lastFps[2], lastFps[3], lastFps[4], lastFps[5], stalls - sampleStalls, rescued);
      LOGD("[timing] queue=%d peak=%u beatmax=%u wait=%d upload=%d submit=%d swap=%d signals=%u waits=%u swaps=%u",
           ms[0], queueMax, maxBeatGap, ms[1], ms[2], ms[3], ms[4], queueCount, s.waits, s.swaps);
    }
    queueCount = queueTotal = queueMax = rescued = maxBeatGap = 0;
    lastBeat = now;
    sampleStalls = stalls;
  }

  void startSample() { readSample(GetTickCount(), 0); }

  void sampleFps()
  {
    unsigned now = GetTickCount(), elapsed = now - sampleTime;
    if (elapsed < 1000) return;
    readSample(now, elapsed > 2500 ? 0 : elapsed);     // resume after a long stall
  }

  void onBeat()
  {
    if (!firstReported && frameCount()) {
      firstReported = true;
      LOG("[view] first frame drawn");
      if (plain) DeleteFileW(plain_mark);
    }
    if (shown != (open() && carplay_live == LIVE_YES ? carplay_w * 4096 + carplay_h : 0)) show();
    if (counting) {
      unsigned now = GetTickCount(), gap = now - lastBeat;
      if (gap > maxBeatGap) maxBeatGap = gap;
      lastBeat = now;
    }
    requestLatest(true);
    if (beats++ % (video_came ? 10u : 20u)) return;
    if (counting) sampleFps();
    updateProperty("car", carplay_link, lastCar);
    updateProperty("size", carplay_size, lastSize);
    updateProperty("live", carplay_live, lastLive);
  }

  void watch()
  {
    ticks = 24;
    if (!timer) timer = startTimer(250, Qt::CoarseTimer);
  }

  void render(bool on)
  {
    if (on == allowed || (on && !loaded)) return;
    allowed = on;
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
  unsigned frames, blank;
  bool firstReported = false;
  bool hasCounter = false, counting = false, overlay = false;
  unsigned sampleTime = 0, sampleFrames[6] = {}, pictureRequests = 0, sampleStalls = 0;
  unsigned lastBeat = 0, maxBeatGap = 0, rescued = 0, queueCount = 0, queueTotal = 0, queueMax = 0;
  int lastMs[5] = { -1, -1, -1, -1, -1 };
  int lastTransfer[5] = { -1, -1, -1, -1, -1 }, lastDirect = -1;
  int lastFps[6] = { -1, -1, -1, -1, -1, -1 }, lastBlocked = -1;
  int lastCar = -99, lastSize = -99, lastLive = -99;
  int beat;                                            /* the timer of onBeat */
  int described;                                       /* the tile: 0 to be given, 1 name and picture, 2 empty */
  unsigned beats, seen;
  unsigned coming = 0;                                 /* timestamp of outstanding notification, 0 if none */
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
  if (link_signal(shell, "2came()", shell, "1onPicture()", "a new picture", Qt::QueuedConnection)) video_came = picture_came;      /* queued: from the decoder's thread to the window's */
  shell->swapConnected = link_signal(view->object(), "2frameSwapped()", shell, "1onFrame()", "frameSwapped", Qt::DirectConnection);
  if (screen_start()) link_signal(view->object(), "2afterRendering()", shell, "1onDraw()", "afterRendering", Qt::DirectConnection);
  if (sysui) {
    link_signal(sysui->object(), "2notifyWillSetWidgetState()", shell, "1onWill()", "notifyWillSetWidgetState");
    link_signal(sysui->object(), "2notifyDidSetWidgetState()", shell, "1onDid()", "notifyDidSetWidgetState");
    SystemUI_StartUpInfo st = sysui->requestGetStartUpInformation();
    LOG("[view] start-up info: resume=%u category=%u audio=%u", st.isResume, st.appCategory, st.audioPriority);
    sysui->requestSwitchImageOperationOnTile(true);
  }
  return shell;
}

void shell_qml_loaded(ViewShell *shell)
{
  QObject *root = reinterpret_cast<QObject *>(shell->view->rootObject());
  if (root) {
    link_signal(root, "2fullScreenAsked()", shell, "1onFull()", "fullScreenAsked");
    link_signal(root, "2command(int,int)", shell, "1onCommand()", "command");
  }
  else LOG("[view] the QML did not load");
  shell->start();
}
