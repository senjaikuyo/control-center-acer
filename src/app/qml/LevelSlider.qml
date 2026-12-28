import QtQuick

// Slider with tick marks. `picked` fires once, when the mouse is released.
Item {
    id: root
    property int from: 0
    property int to: 10
    property int value: 0
    property int ticks: 10
    property bool available: true
    property string handle: "cc40/image/style_1/system/handle_slider.png"
    signal picked(int chosen)
    readonly property int shown: area.pressed ? area.current : value
    readonly property real position: Math.max(0, Math.min(1, (shown - from) / (to - from)))

    height: 34
    opacity: available ? 1 : 0.4

    Stripes {
        width: root.width
        height: 12
        name: "kbled/image/style1/bar_slider_long.png"
        value: root.position * 100
    }
    Rectangle { y: 18; width: root.width; height: 1; color: "#5a5a5a" }
    Repeater {
        model: root.ticks + 1
        Rectangle { x: index * (root.width - 1) / root.ticks; y: 15; width: 1; height: 3; color: "#8a8a8a" }
    }
    Art { name: root.handle; x: root.position * root.width - 13; y: 8 }
    MouseArea {
        id: area
        property int current: 0
        anchors.fill: parent
        anchors.margins: -10
        enabled: root.available
        cursorShape: Qt.PointingHandCursor
        preventStealing: true
        function pick(mouseX) {
            var ratio = Math.max(0, Math.min(1, (mouseX - 10) / root.width))
            current = Math.round(root.from + ratio * (root.to - root.from))
        }
        onPressed: mouse => pick(mouse.x)
        onPositionChanged: mouse => { if (pressed) pick(mouse.x) }
        onReleased: root.picked(current)
    }
}
