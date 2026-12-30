// Stay independent of the main page, its theme, images and controls.
import QtQuick 2.0

Item {
    width: 768
    height: 1024
    property int safeX: 0
    property int safeY: 0
    property int safeWidth: 0
    property int safeHeight: 0
    property int freeY: 0
    property int layoutState: 0

    Rectangle {
        objectName: "recoveryPanel"
        visible: (layoutState === 3 || layoutState === 4) && width > 0 && height > 0
        x: safeX
        y: freeY
        width: Math.max(0, safeWidth)
        height: Math.max(0, safeY + safeHeight - freeY)
        clip: true
        color: "#101e2e"

        Column {
            anchors.centerIn: parent
            width: Math.max(0, parent.width - 64)
            spacing: 18
            Text {
                objectName: "recoveryTitle"
                width: parent.width
                font.pixelSize: 34
                color: "#ffffff"
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                text: "Northline couldn't load its screen"
            }
            Text {
                objectName: "recoverySteps"
                width: parent.width
                font.pixelSize: 27
                color: "#c8deed"
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                text: "Press Home. Open Homebrew and reinstall Northline or choose an earlier version."
            }
        }
    }
}
