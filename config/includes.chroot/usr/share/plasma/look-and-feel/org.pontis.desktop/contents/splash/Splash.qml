import QtQuick

Rectangle {
    id: fond
    color: "#0b1430"
    property int stage
    Column {
        anchors.centerIn: parent
        spacing: 28
        Image {
            anchors.horizontalCenter: parent.horizontalCenter
            source: "logo.png"
            width: 160; height: 160
        }
        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            width: 240; height: 6; radius: 3
            color: "#1d3f72"
            Rectangle {
                height: parent.height; radius: 3
                width: parent.width * Math.min(fond.stage, 6) / 6
                color: "#2ec4b6"
                Behavior on width { NumberAnimation { duration: 300 } }
            }
        }
    }
}
