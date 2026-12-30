// Modified by palmsnipe for Northline 0.4.21 on 2026-12-30. See NOTICE.txt.
// Northline - the page: how things stand, one button, and the place for the iPhone's picture. From Lysview, with all else taken out.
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
    property int pictureHeight: 0                 // of the iPhone's picture while it is on the screen
    property int usbState: 0
    property int lent: 0
    property int testState: 0
    property int testSeconds: 0
    property int testRate: 0
    property bool showRate: false
    property int drawRate: -1
    property int dim: 0                           // the iPhone's map on the driver display: 0 off, 1 waits for the iPhone, 2 it has to be connected again, 3 it is asked, 4 it sends none, 5 there; below 0: why not (DIM_ in carplay_core.h)
    property int mapResult: 0
    property int dimRate: 0                       // pictures a second that were chosen, 0: never
    property int dimChip: 0                       // 1: the car's video chip decodes the map, 0: the processor
    property int route: 0                         // who guides a route: 0 nobody, 1 the iPhone, 2 the car's own navigation, which ends the iPhone's
    signal fullScreenAsked()
    signal command(int what, int value)           // 1: the full size, from the iPhone's next connection on; 2: show CarPlay, 0 ends it; 3: a finger comes down on it; 4: the map on the driver display, 30 or 60 a second, 0 off; 5: 1 the video chip decodes it, 0 the processor
    property bool large: size === 1 || size === 2 // what is wanted
    property bool full: layoutState === 4
    property bool shown: layoutState === 3 || layoutState === 4      // not by way of `full`, which may be a moment behind
    property bool showing: shown && live === 2

    // ---- by itself: CarPlay in the tile and in full view, and the way from one to the other ----
    property bool transitioning: false
    property bool fresh: true                     // not in full view since the app was opened
    property bool opening: false                  // just opened: goes to full view as soon as an iPhone is there
    onLayoutStateChanged: {
        if (layoutState === 2) { fresh = true; opening = false }
        else if (layoutState === 3) { if (fresh && !opening) { opening = true; patience.restart() } }
        else if (layoutState === 4) { fresh = false; opening = false }
    }
    onShownChanged: if (shown) goLive.restart(); else { goLive.stop(); command(2, 0) }
    onCarChanged: {
        if (car !== 2) return
        if (shown) goLive.restart()
    }
    Timer { id: patience; interval: 120000; onTriggered: plane.opening = false }      // an iPhone that comes much later does not take the screen
    // A change of widget state or an unplug cancels the pending timer.
    // Start a fresh wait only while this opening still owns the tile.
    Timer {
        interval: 700
        running: plane.opening && plane.layoutState === 3 && !plane.transitioning && plane.car === 2
        onTriggered: if (plane.opening && plane.layoutState === 3 && !plane.transitioning && plane.car === 2) plane.toFull()
    }
    Timer { id: goLive; interval: 500; onTriggered: if (plane.shown && plane.live < 1) plane.show() }
    Timer { id: asked; interval: 1000 }           // until the answer is here, there is no button to press
    function toFull() { opening = false; fullScreenAsked() }
    function show() { asked.restart(); command(2, 1) }

    property string says: {
        if (car === -3) return "Another CarPlay app is running, and only one can. Uninstall Lysview if you have it, then restart the screen."
        if (car === -2) return "This car has another CarPlay program. Nothing was changed."
        if (car === -1) return "The car's CarPlay program is out of reach. Nothing was changed."
        if (car === 0) return "Looking for the car's CarPlay program."
        if (car === 1 && full) {
            if (usbState === -2) return "Use one diagnostics stick"
            if (usbState === -1) return "Check USB and log storage"
            if (usbState === 1) return "Copying logs to USB…"
            if (usbState === 2) return "Logs copied · Northline finished"
            if (usbState === 3) return "Remove USB until this clears"
            if (testState >= 3) return "Insert USB with Northline-logs"
        }
        if (car === 1) return "Connect the iPhone."
        if (live === -1) return "The car's CarPlay picture was not found."
        if (live === -2) return "The car's CarPlay program did not answer."
        if (live === -3) return "The iPhone sent no picture."
        if (live === -6) return "CarPlay touch input is unavailable."
        if (live === -4) return "The car has no second video decoder free."
        if (live === 1 || goLive.running || asked.running) return "Opening CarPlay."
        return "The iPhone is connected."
    }

    // Choose before connecting. Preserve the saved decoder fallback across starts.
    function mapMode(rate) {
        if (rate && !dimChip) command(5, 0)
        command(4, rate)
    }
    property bool mapOn: dim > 0 || dim < -3
    property string lastMap: {
        if (mapResult === 5) return "Last connection · map drawn"
        if (mapResult === 7) return "Map received · check Show Map in Sensus"
        if (mapResult === 6) return "End the route in Volvo navigation first"
        if (mapResult === 2) return "Reconnect with Northline open"
        if (mapResult === 4 || mapResult === 3) return "No map yet · start an iPhone route"
        if (mapResult === -5) return "Map paused · try 30 fps"
        if (mapResult === -4) return "Map decoder unavailable"
        return ""
    }

    // The iPhone learns of the map when it connects, so it is chosen while CarPlay is not on the screen.
    property string dimSays: {
        if (dim === -5) return "It was turned off, as CarPlay fell behind. It is tried again when the iPhone connects."
        if (dim === -4) return "No decoder could be had for it."
        if (dim === -3) return "This car has another CarPlay program. There is no map for it yet."
        if (dim === -2) return "The car's CarPlay program is out of reach."
        if (dim === -1) return "The iPhone did not connect with it, so it was turned off."
        if (dim > 0 && route === 2) return "The car's own navigation is guiding, which ends the iPhone's route. Cancel it there."
        if (dim === 0) return "Experimental. The map can freeze CarPlay or restart Sensus. Test only while parked."
        if (dim === 1 && lastMap) return lastMap + "."
        if (dim === 1) return "Select Show Map in Sensus, then connect the iPhone. Start navigation on the phone."
        if (dim === 3) return "Asking the iPhone for its map."
        if (dim === 4) return "This iPhone sends no map."
        if (dim === 5) return mapResult === 5 ? "Map drawn. Check the driver display." : "Map received. Waiting for the driver display."
        return "Unplug the iPhone and connect it again."
    }

    Rectangle {
        id: box
        objectName: "box"
        visible: plane.safeWidth > 0
        x: plane.safeX; y: plane.safeY
        width: plane.safeWidth; height: plane.safeHeight
        clip: true
        color: T.surface

        Column {
            id: middle
            visible: !plane.showing
            anchors.centerIn: parent; anchors.verticalCenterOffset: (plane.freeY - plane.safeY) / 2 - (dimPart.visible ? 190 : 0)
            width: parent.width - 72
            spacing: 32
            Image { anchors.horizontalCenter: parent.horizontalCenter; width: 64; height: 64; source: "phone.png"; opacity: plane.car === 2 ? 1 : 0.5 }
            Text {
                objectName: "says"
                width: parent.width; horizontalAlignment: Text.AlignHCenter
                text: plane.testState === 1 && plane.car === 1 ? "Connect your iPhone and open full view" : plane.says; color: T.text; font.pixelSize: 32; wrapMode: Text.WordWrap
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
        }

        Column {
            id: dimPart
            objectName: "dimPart"
            visible: plane.full && !plane.showing && plane.car > 0 && plane.live !== 1 && !goLive.running && !asked.running
            x: 36; width: parent.width - 72
            anchors.bottom: parent.bottom; anchors.bottomMargin: 36
            spacing: 16
            Key {
                objectName: "benchmark"
                visible: plane.car === 1
                width: parent.width; height: 72; size: 25
                on: plane.testState === 1
                label: plane.testState === 1 ? "Armed · tap to cancel" :
                       plane.testState >= 3 ? (plane.testState === 3 ? "Complete" : "Partial") +
                            " · " + (plane.testRate / 10).toFixed(1) + " FPS · Test again" : "Arm 60 s test"
                onTapped: plane.command(7, plane.testState === 1 ? 0 : 1)
            }
            Row {
                spacing: 12
                Text { width: dimPart.width - 242; height: 72; verticalAlignment: Text.AlignVCenter
                       text: "Map on the driver display"; color: T.text; font.pixelSize: 28 }
                Key {
                    objectName: "rateSwitch"
                    width: 230; height: 72; size: 25
                    label: plane.showRate ? "Hide FPS" : "Show FPS"
                    on: plane.showRate
                    onTapped: { plane.showRate = !plane.showRate; plane.command(6, plane.showRate ? 1 : 0) }
                }
            }
            Row {
                spacing: 12
                Repeater {
                    model: ["Off", "On · 60 fps", "On · 30 fps"]
                    Key {
                        objectName: "dim" + index
                        width: (dimPart.width - 24) / 3; height: 84; size: 25
                        on: index === (!plane.mapOn ? 0 : plane.dimRate === 30 ? 2 : 1)
                        label: modelData
                        onTapped: plane.mapMode(index === 1 ? 60 : index === 2 ? 30 : 0)
                    }
                }
            }
            Text { objectName: "dimSays"; width: parent.width; height: 64; text: plane.dimSays; color: T.text2; font.pixelSize: 24; wrapMode: Text.WordWrap }
        }

        Key {                                      // the way there from the home screen, where there is no room for it
            objectName: "toDim"
            visible: plane.layoutState === 3 && !plane.showing && plane.car === 1 && plane.large && !goLive.running && !asked.running
            x: 36; width: parent.width - 72; height: 72; size: 28
            anchors.bottom: parent.bottom; anchors.bottomMargin: 24
            on: false
            label: "Driver map · " + (plane.mapOn ? plane.dimRate + " fps" : "Off") + "    /    Diagnostics"
            onTapped: plane.toFull()
        }

        Text {
            objectName: "small"
            x: 40; width: parent.width - 80
            anchors.bottom: parent.bottom; anchors.bottomMargin: 36
            visible: plane.full && plane.showing && plane.pictureHeight > 0 && plane.pictureHeight < 600
            color: T.text2; font.pixelSize: 24; wrapMode: Text.WordWrap
            text: "For the full size, unplug the iPhone and connect it again. If it stays small, restart the screen without the iPhone."
        }
        Rectangle {
            objectName: "rateBadge"
            visible: (plane.showRate || plane.testState === 2) && plane.full && plane.showing && plane.pictureHeight === 856
            width: 80; height: 80; radius: 40
            anchors.right: parent.right; anchors.rightMargin: 8; y: 8
            color: T.surface
            Text { anchors.centerIn: parent; color: T.text; font.pixelSize: 30
                   text: plane.testState === 2 ? Math.max(0, 60 - plane.testSeconds) + "s" : plane.drawRate < 0 ? "–" : plane.drawRate.toString() }
        }
        MouseArea {
            objectName: "touch"
            anchors.fill: parent
            enabled: plane.showing
            // Home can move this MouseArea under a finger held on CarPlay.
            // Only a fresh press in the settled tile can request fullscreen.
            property bool tilePress: false
            onPressed: {
                tilePress = plane.layoutState === 3 && !plane.transitioning
                if (plane.full) {
                    var xScreen = Math.floor(mouse.x + plane.safeX)
                    var yScreen = Math.floor(mouse.y + plane.safeY)
                    plane.command(3, yScreen * 1024 + xScreen)
                }
            }
            onClicked: if (tilePress && plane.layoutState === 3 && !plane.transitioning) plane.toFull()
        }
    }
}
