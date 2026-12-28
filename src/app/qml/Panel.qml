import QtQuick

// A titled box of the bottom row: solid heading, dashed body.
Item {
    id: root
    property string title

    Rectangle { width: root.width; height: 28; color: "transparent"; border.color: "#b4b4b4" }
    Txt { lx: 10; cy: 13; size: 20; text: root.title }
    Canvas {
        y: 28
        width: root.width
        height: root.height - 28
        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            ctx.strokeStyle = "#8a8a8a"
            ctx.lineWidth = 1
            ctx.setLineDash([3, 3])
            ctx.strokeRect(0.5, 0.5, width - 1, height - 1)
        }
    }
}
