// Modified by palmsnipe for Northline 0.2.0 on 2026-12-27. See NOTICE.txt.
// CarPlay Full - the button. From Lysview.
import QtQuick 2.0
import "Theme.js" as T

Rectangle {
    id: key
    property string label: ""
    property bool on: true                         // false: another one of its row is chosen
    property int size: 40
    signal tapped()
    radius: 18
    color: press.pressed ? T.primaryDown : on ? T.primary : T.quiet
    Text { anchors.centerIn: parent; text: key.label; color: T.onPrimary; font.pixelSize: key.size }
    MouseArea { id: press; anchors.fill: parent; onClicked: key.tapped() }
}
