#!/usr/bin/env python3
# Modified by palmsnipe for Northline on 2026-12-27. See NOTICE.txt and README.md.
"""Drives the packaged page on a PC the way shell/shell.cpp does on the unit.

  python build.py && python tests/test_page.py [folder for screenshots]
  Set APP_PKG to the application root to check QML before packaging.

Needs PySide6. A PC has Qt 6, the unit Qt 5.1. tests/test_unit.py runs the program itself."""
import os
import sys
import traceback

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
from PySide6.QtCore import QPoint, Qt, QUrl, qInstallMessageHandler  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtQuick import QQuickItem, QQuickView  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.abspath(os.environ.get("APP_PKG") or os.path.join(ROOT, "build", "pkg"))
SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
warnings, failed, commands, full = [], [], [], []


def broken(*what):                                             # else Qt keeps the program alive after an error
    traceback.print_exception(*what); sys.stdout.flush(); os._exit(1)


sys.excepthook = broken


def check(what, ok, seen=""):
    print(("ok    " if ok else "FAILED") + " " + what + ("" if ok else "   " + str(seen)))
    if not ok:
        failed.append(what)


app = QGuiApplication(sys.argv[:1])
if sys.platform == "darwin":
    from PySide6.QtGui import QFont
    app.setFont(QFont("Helvetica"))
qInstallMessageHandler(lambda kind, where, text: warnings.append(text))
view = QQuickView()
view.setResizeMode(QQuickView.SizeRootObjectToView)
view.resize(768, 1024)
view.setSource(QUrl.fromLocalFile(os.path.join(PKG, "qml", "main.qml")))
view.show()
root = view.rootObject()


def part(name, among=None):
    """by its name, also inside a Repeater, which findChild does not see"""
    for item in [root] if among is None else among.childItems():
        found = item if item.objectName() == name else part(name, item)
        if found: return found


root.command.connect(lambda what, value: commands.append((what, value)))
root.fullScreenAsked.connect(lambda: full.append(1))


def tell(**values):
    for k, v in values.items():
        root.setProperty(k, v)
    QTest.qWait(60)


def place(state):
    """what the test car's unit said for the home screen and for full view"""
    x, y, w, h, free = (8, 320, 748, 576, 499) if state == 3 else (10, 56, 748, 856, 56)
    tell(safeX=x, safeY=y, safeWidth=w, safeHeight=h, freeY=free, layoutState=state)


def look(name):
    """a screenshot, and whether every visible text and button is inside the app's place and clear of the others"""
    box, areas = part("box"), []
    inside = box.mapRectToScene(box.boundingRect())

    def walk(item):
        if not item.isVisible():
            return
        text = item.property("text")
        if text or item.property("label"):
            r = item.mapRectToScene(item.boundingRect())
            r.setWidth(min(r.width(), item.property("contentWidth") or r.width()))
            check("%s: inside: %s" % (name, text or item.property("label")), inside.contains(r) and not item.property("truncated"), r)
            areas.append((r, text or item.property("label")))
        if not item.property("label"):
            for c in item.childItems():
                walk(c)
    walk(box)
    for i, (a, s) in enumerate(areas):
        for b, t in areas[i + 1:]:
            if a.intersects(b):
                check("%s: '%s' and '%s' are apart" % (name, s, t), False, (a, b))
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        view.grabWindow().save(os.path.join(SHOTS, name + ".png"))


def tap(name):
    item = part(name)
    QTest.mouseClick(view, Qt.LeftButton, Qt.NoModifier, item.mapToScene(QPoint(int(item.width() / 2), int(item.height() / 2))).toPoint())
    QTest.qWait(30)


def check_background(state, *, covered=False):
    box = part("box")
    color = box.property("color")
    check(state + ": the touch container stays visible", box.isVisible() and part("touch").isVisible())
    check(state + ": background coverage", color.alpha() == (0 if covered else 255), color)


def did(what, *expected):
    """the commands since the last time"""
    check(what, commands == list(expected), commands); commands.clear()


def asked(what, times):
    """how often full view was asked for since the last time"""
    check(what, len(full) == times, full); full.clear()


says = lambda: part("says").property("text") if part("says").isVisible() else ""
button = lambda: part("again").property("label") if part("again").isVisible() else ""
wait = QTest.qWait

tell(car=2, size=2); commands.clear()
place(3); wait(150); asked("the unit is left to finish its move first", 0)
wait(500); asked("opened with an iPhone connected: full view, without a tap", 1); did("and CarPlay already starts", (2, 1))
tell(live=1); place(4); wait(700); wait(400); look("asking"); check("it says so, and there is no button", says() == "Opening CarPlay." and not button(), (says(), button()))
did("it is not asked for twice")
check_background("opening")
tell(live=2, pictureWidth=748, pictureHeight=856); look("live"); check("the page makes room", not says() and not button() and not part("small").isVisible())
check_background("full picture", covered=True)
badge, digits = part("fpsBadge"), part("fpsDigits")
check("no swap signal leaves the counter hidden", not badge.isVisible())
tell(videoFps=-1)
check("diagnostics are opt-in", not badge.isVisible())
tell(diagnosticMode=0)
check("warm-up is not an FPS reading", badge.isVisible() and digits.property("text") == "--")
check("opaque badge fills the exact opening in the GL strip",
      badge.mapToScene(QPoint(0, 0)) == QPoint(470, 56) and badge.width() == 288 and badge.height() == 48
      and badge.property("color").alpha() == 255)
labels = [part("fpsLabel%d" % i) for i in range(6)]
numbers = [part("stage%d" % i) for i in range(5)] + [digits]
check("stage labels are ordered", [label.property("text") for label in labels] == ["IN", "DEC", "BUF", "UI", "GL", "FPS"])
check("no synthetic values before sampling", all(n.property("text") == "--" for n in numbers))
tell(inputFps=60, decodeFps=59, bufferFps=58, requestFps=50, drawFps=28, videoFps=27)
check("each digit is bound to its own channel", [n.property("text") for n in numbers] == ["60","59","58","50","28","27"])
look("pipeline")
if SHOTS:
    # An illustrative slow renderer. Capture the actual badge without the
    # blank space where the native GLES video would be on the car.
    tell(inputFps=60, decodeFps=60, bufferFps=60, requestFps=60, drawFps=28, videoFps=28)
    preview = badge.grabToImage()
    for _ in range(50):
        if not preview.image().isNull(): break
        QTest.qWait(20)
    check("badge preview saved", preview.saveToFile(os.path.join(SHOTS, "diagnostic-example.png")))
tell(queueBlocked=1)
check("queue pressure is flagged", labels[0].property("text") == "IN!" and labels[0].property("color").name() == "#ffbe55")
check("the live view has no mode switch", not part("timingToggle").isVisible())
tell(diagnosticMode=1, queueMs=77, waitMs=-1, uploadMs=0, submitMs=123, swapMs=1001, videoFps=28)
check("timing labels replace only the first five stages",
      [label.property("text") for label in labels] == ["Q", "WAIT", "UP", "DRAW", "SWP", "FPS"])
check("timings distinguish missing from zero and keep the swap rate",
      [n.property("text") for n in numbers] == ["77", "--", "0", "123", "999+", "28"])
check("timings fit in the same rectangle", all(n.parentItem().boundingRect().contains(
      n.mapRectToItem(n.parentItem(), n.boundingRect())) for n in numbers + labels))
look("timings")
tap("fpsBadge"); did("taps on timings also reach CarPlay", (3, 1))
tell(diagnosticMode=0)
tell(queueBlocked=0)
check("queue pressure can clear", labels[0].property("text") == "IN")
for fps in (0, 9, 30, 120, 60):
    tell(inputFps=fps, decodeFps=fps, bufferFps=fps, requestFps=fps, drawFps=fps, videoFps=fps)
    check("counter fits: %d" % fps, all(n.isVisible() and n.property("text") == str(fps)
          and n.parentItem().boundingRect().contains(n.mapRectToItem(n.parentItem(), n.boundingRect())) for n in numbers))
look("fps-60")
image = view.grabWindow()
check("green digits are drawn in the top right", not image.isNull() and sum(
    image.pixelColor(x, y).name() == "#39ff75" for x in range(710, 758) for y in range(56, 104)) > 40)
tap("fpsBadge"); did("the counter passes taps through to CarPlay", (3, 1))
tell(pictureWidth=736); check_background("narrow picture")
check("no badge on a narrow picture", not badge.isVisible())
tell(pictureWidth=748, safeX=11); check_background("shifted layout")
check("no badge on a shifted layout", not badge.isVisible())
tell(safeX=10); check_background("full picture restored", covered=True)
tap("touch"); did("a finger on the picture is told", (3, 1)); asked("and is nothing else", 0)
place(3); wait(1000); look("tile, live"); did("the home button: CarPlay goes on in the tile"); asked("and it stays there", 0)
check("with nothing of the page over it", not says() and not button())
check_background("tile")
check("no badge in the home tile", not badge.isVisible())
tap("touch"); asked("a tap on the small picture leads to full view", 1); did("and is not passed on")
place(4); place(3); wait(700); asked("and home again", 0)
place(2); did("closing the tile ends it", (2, 0)); tell(live=0, pictureWidth=0, pictureHeight=0)
place(3); wait(600); asked("the next opening leads to full view again", 1); did("with CarPlay", (2, 1))
place(4); tell(live=2, pictureWidth=748, pictureHeight=480, size=1); look("live, small"); check("a small picture says how it gets large", part("small").isVisible())
check_background("short picture")
check("no badge on the short picture", not badge.isVisible())
place(3); check("but not in the tile", not part("small").isVisible())
place(4); tell(size=2, live=0, pictureWidth=0, pictureHeight=0); wait(1100); look("given back"); check("the iPhone gave the screen back: a button, and nothing by itself", button() == "CarPlay" and not commands, (button(), commands))
check_background("given back")
check("no badge when CarPlay has ended", not badge.isVisible())
tap("again"); did("which opens it", (2, 1)); check("and goes", not button(), button())
for live, why in ((-1, "not found"), (-2, "did not answer"), (-3, "sent no picture"), (-4, "no second video decoder")):
    tell(live=live); wait(1000); look("ended %d" % live); check("why it ended: " + why, why in says() and button() == "Try again", (says(), button()))
tell(size=0); tap("again"); did("a tap sets the size too, if it is not", (1, 1), (2, 1))
place(3); wait(1100); look("tile, ended"); check("the same in the tile", button() == "Try again"); commands.clear(); full.clear()

tell(live=0, car=1, size=2); wait(1000); look("no iPhone"); check("no iPhone", says() == "Connect the iPhone." and not button(), (says(), button()))
mode, selected = part("timingToggle"), part("selectedView")


def check_mode(current, action):
    check("disconnected view identifies " + current, selected.isVisible() and selected.property("text") == "Diagnostics · " + current)
    check("next action is " + action, mode.isVisible() and mode.property("label") == action)


check_mode("Frame rates", "Show timings (ms)")
tell(videoFps=-2)
check("no diagnostic controls without the swap callback", not selected.isVisible() and not mode.isVisible())
tell(videoFps=-1)
tap("timingToggle")
check_mode("Timings (ms)", "Show copy & upload")
look("select timings")
tap("timingToggle")
check_mode("Copy & upload", "Hide diagnostics")
look("select copy")
tap("timingToggle")
check_mode("Off", "Show frame rates")
tap("timingToggle")
check_mode("Frame rates", "Show timings (ms)")
tap("timingToggle"); tap("timingToggle")
did("switching diagnostics only sends overlay commands", (4,1), (4,1), (4,0), (4,1), (4,1), (4,1))
tell(car=2); wait(600); did("the iPhone comes: CarPlay by itself", (2, 1)); asked("in the tile, if that was open for long", 0)
check("a connected phone hides both mode controls", not mode.isVisible() and not selected.isVisible())
place(4); tell(live=2, pictureWidth=748, pictureHeight=856, queueBlocked=1)
check_background("copy and upload", covered=True)
check("copy selection survives connecting and entering full view",
      badge.isVisible() and [label.property("text") for label in labels] == ["AGE", "CP", "Y", "UV", "PAIR", "FPS"])
check("copy mode shows no synthetic measurements", all(n.property("text") == "--" for n in numbers))
tell(ageMs=19, copyMs=8, yMs=5, uvMs=0, videoFps=28)
for pairs in (1, 2, 3):
    tell(pairCount=pairs)
    check("copy and upload fields with %d texture pairs" % pairs,
          [n.property("text") for n in numbers] == ["19", "8", "5", "0", str(pairs), "28"])
check("copy view retains green FPS and ignores the IN warning",
      digits.property("color").name() == "#39ff75" and labels[0].property("color").name() == "#b6c9c3")
look("copy and upload")
tap("fpsBadge"); did("taps on copy measurements reach CarPlay", (3, 1))
tell(directFrames=1)
check("even one direct upload marks DIR without changing the pair count or packed copy time",
      labels[4].property("text") == "DIR" and numbers[4].property("text") == "3" and numbers[1].property("text") == "8")
tell(directFrames=28, copyMs=-1)
check("no packed copies leave CP unavailable while DIR shows the active pair count",
      [n.property("text") for n in numbers] == ["19", "--", "5", "0", "3", "28"])
look("direct upload")
tell(directFrames=0)
check("a sample without direct uploads restores PAIR", labels[4].property("text") == "PAIR" and numbers[4].property("text") == "3")
tell(ageMs=1000, copyMs=-1, yMs=123, uvMs=987, pairCount=-1, videoFps=60)
check("copy mode distinguishes missing and oversized measurements",
      [n.property("text") for n in numbers] == ["999+", "--", "123", "987", "--", "60"])
check("all copy labels and measurements fit their cells", all(n.parentItem().boundingRect().contains(
      n.mapRectToItem(n.parentItem(), n.boundingRect())) for n in numbers + labels))
place(3); check("copy view stays out of the home tile", not badge.isVisible())
place(2); commands.clear(); tell(car=1, live=0, pictureWidth=0, pictureHeight=0, videoFps=-1)
place(3); wait(600); did("opened without an iPhone: asked for all the same, it costs nothing", (2, 1)); asked("it stays on the home screen", 0)
check_mode("Copy & upload", "Hide diagnostics")
look("tile, no iPhone"); tell(car=2); wait(600); asked("until the iPhone is there", 1)
commands.clear(); place(2); commands.clear(); place(3); place(2); wait(700); asked("closed at once: no full view", 0); did("and no CarPlay", (2, 0))
place(4); tell(car=1, size=0); wait(1700); look("size left alone"); commands.clear(); tap("again"); did("after a bad start the size is set by a tap", (1, 1))
for car, why in ((-1, "out of reach"), (-2, "another CarPlay program"), (-3, "Another CarPlay app"), (0, "Looking for")):
    tell(car=car); look("car %d" % car); check(why, why in says() and not button(), (says(), button()))
place(3); look("tile, Northline")
warnings = [w for w in warnings if "Injection of parameters" not in w]      # Qt 6 wants another way to write it, which Qt 5.1 does not know
check("no warnings from the page", not warnings, warnings)
sys.exit(1 if failed else 0)
