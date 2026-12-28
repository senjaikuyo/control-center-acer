import QtQuick

// The hatched progress bar: grey all the way, cyan up to `value` percent.
Item {
    id: root
    property real value: 0
    property string name: "cc40/image/style_1/system/bar_status_1018.png"
    width: 441
    height: 15

    Art { name: root.name; tint: "646464"; width: root.width; height: root.height }
    Item {
        clip: true
        width: root.width * Math.max(0, Math.min(100, root.value || 0)) / 100
        height: root.height
        // The original lets the grey show through the cyan.
        opacity: 0.55
        Art { name: root.name; tint: "00ccff"; width: root.width; height: root.height }
    }
}
