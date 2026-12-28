import QtQuick

// The arrow at either end of the bottom scrollbar.
Canvas {
    property bool pointsLeft: false
    width: 18
    height: 24
    onPaint: {
        var ctx = getContext("2d")
        ctx.strokeStyle = "#9a9a9a"
        ctx.lineWidth = 4
        ctx.moveTo(pointsLeft ? 15 : 3, 2)
        ctx.lineTo(pointsLeft ? 3 : 15, 12)
        ctx.lineTo(pointsLeft ? 15 : 3, 22)
        ctx.stroke()
    }
}
