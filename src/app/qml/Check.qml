import QtQuick

Item {
    id: root
    property string text
    property bool checked: false
    property bool available: true
    property real size: 22
    signal clicked()

    width: 34 + label.width
    height: 30
    opacity: available ? 1 : 0.85

    Art {
        y: 2
        name: "cc40/image/style_1/system/" + (root.checked ? "btn_enable.png" : "btn_disable.png")
        tint: root.checked ? "00ccff" : "5f5f5f"
    }
    Txt {
        id: label
        lx: 34
        cy: root.height / 2
        size: root.size
        text: root.text
        color: root.checked ? "#00ccff" : "#5f5f5f"
    }
    Tap {
        anchors.fill: parent
        enabled: root.available
        onClicked: root.clicked()
    }
}
