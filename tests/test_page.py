#!/usr/bin/env python3
"""Drives the packaged page on a PC the way shell/shell.cpp does on the unit.

  python build.py && python tests/test_page.py [folder for screenshots]

Needs PySide6. A PC has Qt 6, the unit Qt 5.1. tests/test_unit.py runs the program itself."""
import os
import sys
import tempfile
import traceback

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
from PySide6.QtCore import QPoint, Qt, QUrl, qInstallMessageHandler  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtQuick import QQuickItem, QQuickView  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

PKG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "pkg")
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
# A broken local import should not prevent the recovery page from loading
# on the same view. Only copy that page to the temporary installation.
def recovery():
    from pathlib import Path
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        broken_page = folder / "main.qml"
        broken_page.write_text("import QtQuick 2.0\nItem { Key {} }")
        fallback = folder / "Recovery.qml"
        fallback.write_bytes((Path(PKG) / "qml" / fallback.name).read_bytes())
        test = QQuickView()
        test.setResizeMode(QQuickView.SizeRootObjectToView)
        test.resize(768, 1024)
        test.setSource(QUrl.fromLocalFile(str(broken_page)))
        check("reproduce missing Key component", test.rootObject() is None and
              any("Key" in e.description() for e in test.errors()))
        warnings.clear()  # expected diagnostic from the intentionally broken page
        test.setSource(QUrl.fromLocalFile(str(fallback)))
        test.show()
        page = test.rootObject()
        check("recovery loads independently", page is not None, test.errors())
        if page is None:
            return
        panel = page.findChild(QQuickItem, "recoveryPanel")
        title = page.findChild(QQuickItem, "recoveryTitle")
        steps = page.findChild(QQuickItem, "recoverySteps")
        check("Homebrew recovery instructions", "Homebrew" in steps.property("text"))
        for state, x, y, h, free in [(3, 8, 320, 576, 499), (4, 10, 56, 856, 56), (2, 0, 0, 0, 0)]:
            for name, value in zip(("layoutState", "safeX", "safeY", "safeWidth", "safeHeight", "freeY"),
                                   (state, x, y, 748, h, free)):
                page.setProperty(name, value)
            QTest.qWait(50)
            if state == 2:
                check("collapsed recovery is hidden", not panel.isVisible())
                continue
            check("recovery stays inside layout %d" % state, panel.isVisible() and
                  (panel.x(), panel.y(), panel.width(), panel.height()) == (x, free, 748, y + h - free))
            column = title.parentItem()
            check("recovery instructions fit layout %d" % state,
                  column.y() >= 0 and column.y() + column.height() <= panel.height() and
                  all(t.property("paintedWidth") <= t.width() for t in (title, steps)))
            if SHOTS:
                os.makedirs(SHOTS, exist_ok=True)
                test.grabWindow().save(os.path.join(SHOTS, "recovery-%d.png" % state))
        test.hide()


recovery()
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
place(3); wait(440); asked("the unit is left to finish its move first", 0)
wait(500); asked("opened with an iPhone connected: full view, without a tap", 1); did("and CarPlay already starts", (2, 1))
tell(live=1); place(4); wait(700); wait(400); look("asking"); check("it says so, and there is no button", says() == "Opening CarPlay." and not button(), (says(), button()))
did("it is not asked for twice")
tell(live=2, pictureHeight=856); look("live"); check("the page makes room", not says() and not button() and not part("small").isVisible())
tap("touch"); did("the center tap includes the fullscreen offset", (3, 484 * 1024 + 384)); asked("and is nothing else", 0)
QTest.mouseClick(view, Qt.LeftButton, Qt.NoModifier, QPoint(48, 812)); wait(30)
did("an off-center tap uses display coordinates", (3, 812 * 1024 + 48))
# Hold a finger in the area common to both views while Home changes the layout.
point = QPoint(360, 700)
QTest.mousePress(view, Qt.LeftButton, Qt.NoModifier, point)
did("the held press reaches CarPlay once", (3, 700 * 1024 + 360))
tell(transitioning=True)
place(3)
tell(transitioning=False)
QTest.mouseRelease(view, Qt.LeftButton, Qt.NoModifier, point)
wait(50)
asked("lifting a fullscreen press on the tile must not reopen fullscreen", 0)
did("the release sends no extra command")
wait(1000); look("tile, live"); did("the home button: CarPlay goes on in the tile"); asked("and it stays there", 0)
check("with nothing of the page over it", not says() and not button())
tell(transitioning=True)
QTest.mousePress(view, Qt.LeftButton, Qt.NoModifier, point)
tell(transitioning=False)
QTest.mouseRelease(view, Qt.LeftButton, Qt.NoModifier, point)
asked("a press during a layout change is not a fresh tile tap", 0)
tap("touch"); asked("a tap on the small picture leads to full view", 1); did("and is not passed on")
place(4); place(3); wait(700); asked("and home again", 0)
place(2); did("closing the tile ends it", (2, 0)); tell(live=0, pictureHeight=0)
place(3); wait(850); asked("the next opening leads to full view again", 1); did("with CarPlay", (2, 1))
place(4); tell(live=2, pictureHeight=480, size=1); look("live, small"); check("a small picture says how it gets large", part("small").isVisible())
place(3); check("but not in the tile", not part("small").isVisible())
place(4); tell(size=2, live=0, pictureHeight=0); wait(1100); look("given back"); check("the iPhone gave the screen back: a button, and nothing by itself", button() == "CarPlay" and not commands, (button(), commands))
tap("again"); did("which opens it", (2, 1)); check("and goes", not button(), button())
for live, why in ((-1, "not found"), (-2, "did not answer"), (-3, "sent no picture"), (-4, "no second video decoder"), (-6, "touch input is unavailable")):
    tell(live=live); wait(1000); look("ended %d" % live); check("why it ended: " + why, why in says() and button() == "Try again", (says(), button()))
tell(size=0); tap("again"); did("a tap sets the size too, if it is not", (1, 1), (2, 1))
place(3); wait(1100); look("tile, ended"); check("the same in the tile", button() == "Try again"); commands.clear(); full.clear()

tell(live=0, car=1, size=2); wait(1000); look("no iPhone"); check("no iPhone", says() == "Connect the iPhone." and not button(), (says(), button()))
shown = lambda name: part(name).isVisible()
check("in the tile there is a way to the driver display's map", shown("toDim") and not shown("dimPart")); full.clear(); commands.clear(); tap("toDim"); asked("it leads to full view", 1); did("and does nothing else")
place(4); look("map, off"); check("there it can be turned on, and is off", shown("dimPart") and part("dim0").property("on") and not part("dim1").property("on") and not shown("toDim"))
check("rate badge is off on launch", not shown("rateBadge"))
tap("benchmark"); did("arm benchmark", (7, 1)); tell(testState=1); look("armed")
tap("benchmark"); did("cancel before connecting", (7, 0)); tell(testState=3, testRate=589)
check("shows measured result", "58.9 FPS" in part("benchmark").property("label"))
tell(testState=0)
tell(usbState=1); check("copy in progress", "Copying logs" in part("says").property("text"))
tell(usbState=-1); check("USB failure never claims success", "Check USB" in part("says").property("text"))
tell(usbState=2); look("copied"); check("USB snapshot confirmed", "Logs copied" in part("says").property("text"))
tell(usbState=3); check("remount for later logs", "Remove USB until this clears" in part("says").property("text"))
tell(usbState=0)
tap("rateSwitch"); did("enable FPS independently", (6, 1))
tap("rateSwitch"); did("disable FPS independently", (6, 0))
tap("dim1"); check("on: the processor, and 60 a second", commands == [(5, 0), (4, 60)], commands); commands.clear(); tell(dimRate=60, dim=1); look("map, on"); check("that is said", part("dim1").property("on") and not part("dim0").property("on") and "connect the iPhone" in part("dimSays").property("text"))
tap("dim2"); did("select reduced map rate", (5, 0), (4, 30))
tell(dim=0, dimRate=0, dimChip=1); tell(dim=1, dimRate=30); look("map saved")
check("saved rate and hardware fallback preserved", not commands and part("dim2").property("on"))
for result in (2, 3, 4, 5, 6, 7, -4, -5):
    tell(mapResult=result); look("last map %d" % result)
check("explains fallback", "30 fps" in part("dimSays").property("text"))
tell(mapResult=0, dimRate=60, dimChip=0)
tell(route=2); look("map, the car guides"); check("a route in the car's own navigation: said what to do", "Cancel it" in part("dimSays").property("text")); tell(route=1); check("not for one of the iPhone's", "Cancel" not in part("dimSays").property("text"))
for dim in (-5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5): tell(dim=dim); look("map %d" % dim)
tell(dim=-5); check("turned off for this connection only: the choice stays", part("dim1").property("on"))
tell(dim=-3); check("not to be had: off", part("dim0").property("on"))
tell(dim=1); tap("dim0"); did("off again", (4, 0)); tell(dim=0); check("and that is said", part("dim0").property("on"))
tap("rateSwitch"); did("FPS enabled for this run", (6, 1))
tell(car=2); wait(700); tell(live=1); check("while CarPlay opens it is not there", not shown("dimPart")); tell(live=2, pictureHeight=856); check("nor over the picture", not shown("dimPart"))
check("optional rate visible in full view", shown("rateBadge"))
tell(live=0, pictureHeight=0); check("rate disappears when video stops", not shown("rateBadge"))
tell(live=0, pictureHeight=0, car=1); wait(1200); place(3); commands.clear(); full.clear()
tell(car=2); wait(600); did("the iPhone comes: CarPlay by itself", (2, 1)); asked("in the tile, if that was open for long", 0)
place(2); commands.clear(); tell(car=1); place(3); wait(600); did("opened without an iPhone: asked for all the same, it costs nothing", (2, 1)); asked("it stays on the home screen", 0)
look("tile, no iPhone"); tell(car=2); wait(160); tell(car=1); wait(850)
asked("a phone unplugged during opening cannot expand the tile", 0)
tell(car=2); wait(160); tell(transitioning=True); wait(950)
asked("wait through a long widget change", 0)
tell(transitioning=False); wait(430); asked("let the tile settle after the change", 0)
wait(440); asked("one expansion after the interrupted opening", 1)
wait(1100); asked("no repeat if the system leaves the tile open", 0)
commands.clear(); place(2); commands.clear(); place(3); place(2); wait(700); asked("closed at once: no full view", 0); did("and no CarPlay", (2, 0))
place(4); tell(car=1, size=0); wait(1700); look("size left alone"); commands.clear(); tap("again"); did("after a bad start the size is set by a tap", (1, 1))
for car, why in ((-1, "out of reach"), (-2, "another CarPlay program"), (-3, "Another CarPlay app"), (0, "Looking for")):
    tell(car=car); look("car %d" % car); check(why, why in says() and not button(), (says(), button()))
place(3); look("tile, Northline")
warnings = [w for w in warnings if "Injection of parameters" not in w]      # Qt 6 wants another way to write it, which Qt 5.1 does not know
check("no warnings from the page", not warnings, warnings)
sys.exit(1 if failed else 0)
