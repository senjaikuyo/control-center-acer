import QtQuick

// One part of the sleep timer. `value` is what is typed, `current` what is saved.
Item {
    id: root
    property string unit
    property int current: 0
    property int max: 59
    readonly property string value: input.text
    signal edited()

    width: 110
    height: 41

    Txt { cy: -10; text: root.unit }
    Rectangle { anchors.fill: parent; color: "transparent"; border.color: "#cccccc" }
    TextInput {
        id: input
        anchors.centerIn: parent
        width: parent.width
        horizontalAlignment: TextInput.AlignHCenter
        color: "white"
        font.family: uiFont
        font.weight: Font.Light
        font.pixelSize: 24 * fontScale
        selectByMouse: true
        validator: IntValidator { bottom: 0; top: root.max }
        onEditingFinished: if (Number(text) !== root.current) root.edited()
        // Without focus the box follows the saved value again.
        onAccepted: focus = false

        // Do not overwrite what is being typed with the next reading.
        Binding on text {
            when: !input.activeFocus
            value: String(root.current)
            restoreMode: Binding.RestoreNone
        }
    }
}
