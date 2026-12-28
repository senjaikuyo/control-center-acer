import QtQuick

// Text placed by its left edge (lx), right edge (rx) or centre (cx), and by
// its vertical centre (cy), which is how positions were read off the original.
Text {
    property real lx: 0
    property real rx: NaN
    property real cx: NaN
    property real cy: 0
    property real size: 18
    // Large numbers: the digits of the stand-in fonts need a little more shrinking.
    property bool digits: false

    x: !isNaN(rx) ? rx - width : !isNaN(cx) ? cx - width / 2 : lx
    y: cy - height / 2
    color: "white"
    font.family: uiFont
    font.weight: Font.Light
    font.pixelSize: size * fontScale * (digits && fontScale < 1 ? 0.95 : 1)
}
