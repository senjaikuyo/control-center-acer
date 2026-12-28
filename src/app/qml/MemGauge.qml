import QtQuick

// The small round dial for memory and storage. Its origin is the dial centre.
Item {
    id: root
    property var percent
    property string label
    property var gigabytes

    Art { x: -50; y: -50; width: 100; height: 100; name: "cc40/image/style_1/system/bg_mem_gauge.png" }
    Art {
        x: -49.4
        y: -53.3
        width: 99.8
        height: 103.7
        name: "cc40/image/style_1/system/pointer_mem_gauge_2.png"
        tint: "00ccff"
        // 0 points left, 100 points 300 degrees further on.
        transform: Rotation {
            origin.x: 49.4
            origin.y: 53.3
            angle: -90 + 3 * (root.percent || 0)
            Behavior on angle { NumberAnimation { duration: 400 } }
        }
    }
    Txt { cx: -58; cy: 0; size: 12; text: "0" }
    Txt { cx: -30; cy: 53; size: 12; text: "100" }
    Txt { id: number; lx: 54; cy: -22; size: 34; text: root.percent ?? "--" }
    Txt { lx: number.x + number.width + 1; cy: -15; size: 16; text: "%" }
    Txt { lx: 55; cy: 8; text: root.label }
    Txt { lx: 55; cy: 34; text: root.gigabytes ? root.gigabytes + "GB" : "" }
}
