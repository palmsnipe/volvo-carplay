// Modified by palmsnipe for Northline on 2026-12-27. See NOTICE.txt and README.md.
// CarPlay Full - the page: how things stand, one button, and the place for the iPhone's picture. From Lysview, with all else taken out.
//
// The window covers all 768 x 1024 pixels, see-through; shell/shell.cpp sets the properties below. 748 x 856 of it are the app's in
// full view. The core draws the iPhone's picture over this page.
//
// Opening the app is all there is to do: with an iPhone connected it asks for full view by itself, once for each opening. After the home button
// the lower part of CarPlay goes on in the app's place on the home screen; a tap there leads back to full view.
import QtQuick 2.0
import "Theme.js" as T

Item {
    id: plane
    width: 768; height: 1024

    property int safeX: 0
    property int safeY: 0
    property int safeWidth: 0
    property int safeHeight: 0
    property int freeY: 0                         // on the home screen the unit takes the touches above this
    property int layoutState: 0                   // 2: closed on the home screen, 3: open there, 4: full view
    property int car: 0                           // the car's CarPlay program. -3: another app shows CarPlay already, -2: another one than we know, -1: out of reach, 0: not found yet, 1: there, 2: with an iPhone
    property int size: 0                          // 0: the car's own, 1: full once the iPhone is unplugged, 2: full
    property int live: 0                          // 0: no, 1: the iPhone is asked, 2: its picture is there, below 0: why it ended
    property int pictureWidth: 0                  // dimensions of the iPhone's picture while it is on the screen
    property int pictureHeight: 0
    property int videoFps: -2                    // -2: no swap signal, -1: waiting for the first sample
    property int inputFps: -1
    property int decodeFps: -1
    property int bufferFps: -1
    property int requestFps: -1
    property int drawFps: -1
    property int queueBlocked: 0
    property int diagnosticMode: 3              // 0: frame rates, 1: timings, 2: copy and upload, 3: off
    property int queueMs: -1
    property int waitMs: -1
    property int uploadMs: -1
    property int submitMs: -1
    property int swapMs: -1
    property int ageMs: -1                      // decoder callback to copy start, including any intentional wait
    property int copyMs: -1
    property int yMs: -1
    property int uvMs: -1
    property int pairCount: -1
    property int directFrames: 0                 // direct uploads in the latest sample, independent of the pair count
    signal fullScreenAsked()
    signal command(int what, int value)           // 1: the full size, from the iPhone's next connection on; 2: show CarPlay, 0 ends it; 3: a finger comes down on it
    property bool large: size === 1 || size === 2 // what is wanted
    property bool full: layoutState === 4
    property bool shown: layoutState === 3 || layoutState === 4      // not by way of `full`, which may be a moment behind
    property bool showing: shown && live === 2

    // ---- by itself: CarPlay in the tile and in full view, and the way from one to the other ----
    property bool fresh: true                     // not in full view since the app was opened
    property bool opening: false                  // just opened: goes to full view as soon as an iPhone is there
    onLayoutStateChanged: {
        if (layoutState === 2) { fresh = true; opening = false }
        else if (layoutState === 3) { if (fresh && !opening) { opening = true; patience.restart(); if (car === 2) goFull.restart() } }
        else if (layoutState === 4) { fresh = false; opening = false }
    }
    onShownChanged: if (shown) goLive.restart(); else { goLive.stop(); command(2, 0) }
    onCarChanged: {
        if (car !== 2) return
        if (opening) goFull.restart()
        if (shown) goLive.restart()
    }
    Timer { id: patience; interval: 120000; onTriggered: plane.opening = false }      // an iPhone that comes much later does not take the screen
    Timer { id: goFull; interval: 400; onTriggered: if (plane.opening && plane.layoutState === 3) plane.toFull() }      // the unit is still moving the tile
    Timer { id: goLive; interval: 500; onTriggered: if (plane.shown && plane.live < 1) plane.show() }
    Timer { id: asked; interval: 1000 }           // until the answer is here, there is no button to press
    function toFull() { opening = false; fullScreenAsked() }
    function show() { asked.restart(); command(2, 1) }

    property string says: {
        if (car === -3) return "Another CarPlay app is running. Close it before opening Northline."
        if (car === -2) return "This car has another CarPlay program. Nothing was changed."
        if (car === -1) return "The car's CarPlay program is out of reach. Nothing was changed."
        if (car === 0) return "Looking for the car's CarPlay program."
        if (car === 1) return "Connect the iPhone."
        if (live === -1) return "The car's CarPlay picture was not found."
        if (live === -2) return "The car's CarPlay program did not answer."
        if (live === -3) return "The iPhone sent no picture."
        if (live === -4) return "The car has no second video decoder free."
        if (live === 1 || goLive.running || asked.running) return "Opening CarPlay."
        return "The iPhone is connected."
    }

    Rectangle {
        id: box
        objectName: "box"
        visible: plane.safeWidth > 0
        x: plane.safeX; y: plane.safeY
        width: plane.safeWidth; height: plane.safeHeight
        clip: true
        // Core draws an opaque picture over this exact rectangle in full view.
        // Skip the background fill only while every pixel is covered. Keep the touch area active.
        property bool covered: plane.full && plane.showing && x === 10 && y === 56
                               && width === 748 && height === 856
                               && plane.pictureWidth === width && plane.pictureHeight === height
        color: covered ? "transparent" : T.surface

        Column {
            visible: !plane.showing
            anchors.centerIn: parent; anchors.verticalCenterOffset: (plane.freeY - plane.safeY) / 2
            width: parent.width - 72
            spacing: diagnostics.visible ? 20 : 32
            Image { anchors.horizontalCenter: parent.horizontalCenter; width: 64; height: 64; source: "phone.png"; opacity: plane.car === 2 ? 1 : 0.5 }
            Text {
                objectName: "says"
                width: parent.width; horizontalAlignment: Text.AlignHCenter
                text: plane.says; color: T.text; font.pixelSize: 32; wrapMode: Text.WordWrap
            }
            Key {                                  // only where it does not go on by itself
                objectName: "again"
                visible: plane.shown && !asked.running && !goLive.running && (plane.car === 2 ? plane.live < 1 : plane.car === 1 && !plane.large)
                width: parent.width; height: 120
                label: plane.car === 1 ? "Use the full size" : plane.live < 0 ? "Try again" : "CarPlay"
                onTapped: {
                    if (!plane.large) plane.command(1, 1)
                    if (plane.car === 2) plane.show()
                }
            }
            Column {
                id: diagnostics
                visible: plane.shown && plane.car === 1 && plane.large && plane.videoFps >= -1
                         && plane.safeY + plane.safeHeight - plane.freeY >= 300
                width: parent.width; spacing: 12
                Text {
                    objectName: "selectedView"
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: "Diagnostics · " + ["Frame rates", "Timings (ms)", "Copy & upload", "Off"][plane.diagnosticMode]
                    color: T.text2; font.pixelSize: 24
                }
                Key {
                    objectName: "timingToggle"
                    width: parent.width; height: 90
                    label: ["Show timings (ms)", "Show copy & upload", "Hide diagnostics", "Show frame rates"][plane.diagnosticMode]
                    onTapped: {
                        plane.diagnosticMode = (plane.diagnosticMode + 1) % 4
                        plane.command(4, plane.diagnosticMode === 3 ? 0 : 1)
                    }
                }
            }
        }

        Text {
            objectName: "small"
            x: 40; width: parent.width - 80
            anchors.bottom: parent.bottom; anchors.bottomMargin: 36
            visible: plane.full && plane.showing && plane.pictureHeight > 0 && plane.pictureHeight < 600
            color: T.text2; font.pixelSize: 24; wrapMode: Text.WordWrap
            text: "For the full size, unplug the iPhone and connect it again. If it stays small, restart the screen without the iPhone."
        }
        // afterRendering leaves just these pixels to Qt. The original touch area
        // stays on top so that even a tap on the digits reaches CarPlay.
        Rectangle {
            objectName: "fpsBadge"
            visible: plane.diagnosticMode !== 3 && box.covered && plane.videoFps >= -1
            anchors.top: parent.top; anchors.right: parent.right
            width: 288; height: 48
            color: "#0c1411"
            Repeater {
                model: 6
                delegate: Item {
                    id: cell
                    x: index * 48; width: 48; height: 48
                    property int rate: {
                        if (index === 5) return plane.videoFps
                        if (plane.diagnosticMode === 2)
                            return index === 0 ? plane.ageMs : index === 1 ? plane.copyMs
                                 : index === 2 ? plane.yMs : index === 3 ? plane.uvMs : plane.pairCount
                        if (plane.diagnosticMode === 1)
                            return index === 0 ? plane.queueMs : index === 1 ? plane.waitMs
                                 : index === 2 ? plane.uploadMs : index === 3 ? plane.submitMs : plane.swapMs
                        return index === 0 ? plane.inputFps : index === 1 ? plane.decodeFps
                             : index === 2 ? plane.bufferFps : index === 3 ? plane.requestFps : plane.drawFps
                    }
                    property bool blocked: plane.diagnosticMode === 0 && index === 0 && plane.queueBlocked !== 0
                    Rectangle {
                        visible: index === 5; anchors.fill: parent; color: "#123320"
                    }
                    Text {
                        objectName: "fpsLabel" + index
                        anchors.horizontalCenter: parent.horizontalCenter; y: 1
                        text: plane.diagnosticMode === 2 ? ["AGE", "CP", "Y", "UV", plane.directFrames > 0 ? "DIR" : "PAIR", "FPS"][index]
                              : plane.diagnosticMode === 1 ? ["Q", "WAIT", "UP", "DRAW", "SWP", "FPS"][index]
                              : cell.blocked ? "IN!" : ["IN", "DEC", "BUF", "UI", "GL", "FPS"][index]
                        color: cell.blocked ? "#ffbe55" : index === 5 ? "#91efb3" : "#b6c9c3"
                        font.pixelSize: 13; font.bold: true
                    }
                    Text {
                        objectName: index === 5 ? "fpsDigits" : "stage" + index
                        anchors.horizontalCenter: parent.horizontalCenter; anchors.verticalCenter: parent.verticalCenter
                        anchors.verticalCenterOffset: 8
                        text: cell.rate < 0 ? "--" : cell.rate > 999 ? "999+" : String(cell.rate)
                        color: index === 5 ? "#39ff75" : "#ffffff"
                        font.pixelSize: cell.rate > 999 ? 14 : cell.rate >= 100 ? 18 : 23
                        font.bold: true
                    }
                }
            }
        }
        MouseArea { objectName: "touch"; anchors.fill: parent; enabled: plane.showing; onPressed: if (plane.full) plane.command(3, 1); onClicked: if (!plane.full) plane.toFull() }
    }
}
