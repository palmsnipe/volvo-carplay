// CarPlay Full - the button. From Lysview.
import QtQuick 2.0
import "Theme.js" as T

Rectangle {
    id: key
    property string label: ""
    signal tapped()
    radius: 18
    color: press.pressed ? T.primaryDown : T.primary
    Text { anchors.centerIn: parent; text: key.label; color: T.onPrimary; font.pixelSize: 40 }
    MouseArea { id: press; anchors.fill: parent; onClicked: key.tapped() }
}
