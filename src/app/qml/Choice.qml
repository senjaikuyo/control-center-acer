import QtQuick

// Number box with a drop-down list.
Item {
    id: root
    property var values: []
    property var value
    property bool available: true
    signal picked(int chosen)

    width: 110
    height: 41
    z: list.visible ? 10 : 0
    onVisibleChanged: if (!visible) list.visible = false

    // A box with its lower right corner cut off, and a cyan corner in the gap.
    Canvas {
        anchors.fill: parent
        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            ctx.strokeStyle = "#cccccc"
            ctx.lineWidth = 1
            ctx.moveTo(0.5, 0.5)
            ctx.lineTo(width - 0.5, 0.5)
            ctx.lineTo(width - 0.5, height - 18)
            ctx.lineTo(width - 18, height - 0.5)
            ctx.lineTo(0.5, height - 0.5)
            ctx.closePath()
            ctx.stroke()
            ctx.fillStyle = "#00ccff"
            ctx.beginPath()
            ctx.moveTo(width, height - 14)
            ctx.lineTo(width, height)
            ctx.lineTo(width - 14, height)
            ctx.fill()
        }
    }
    Txt { cx: 46; cy: 21; size: 24; text: root.value ?? "--" }
    Tap {
        anchors.fill: parent
        enabled: root.available
        onClicked: list.visible = !list.visible
    }
    Column {
        id: list
        visible: false
        y: root.height
        Repeater {
            model: root.values
            Rectangle {
                width: root.width
                height: 30
                color: item.containsMouse ? "#003b4a" : "black"
                border.color: "#444444"
                Txt { cx: root.width / 2; cy: 15; text: modelData }
                Tap {
                    id: item
                    anchors.fill: parent
                    onClicked: { list.visible = false; root.picked(modelData) }
                }
            }
        }
    }
}
