import QtQuick
import QtQuick.Window

Item {
    id: root
    property int page: 0
    property var window
    signal picked(int index)
    signal info()
    readonly property bool fullScreen: window.visibility === Window.FullScreen

    width: 1920
    height: 92

    MouseArea {
        width: parent.width
        height: 40
        onPressed: if (!root.fullScreen) root.window.startSystemMove()
    }
    Rectangle { x: 779; width: 72; height: 2; color: "#1b8fe0" }
    Rectangle { x: 851; width: 290; height: 2; color: "#303030" }
    Txt { cx: 960; cy: 18; size: 21; text: "Control Center"; font.weight: Font.Normal }
    Rectangle { y: 40; width: parent.width; height: 1; color: "#3300ccff" }

    Repeater {
        model: [
            { at: 1738, action: "info" },
            { at: 1797, action: "minimize" },
            { at: 1843, action: "full" },
            { at: 1888, action: "close" }
        ]
        Rectangle {
            x: modelData.at - 12
            width: 44
            height: 32
            color: button.containsMouse ? "#5a5a5a" : "transparent"
            Art {
                x: 12
                y: 5
                width: 20
                height: 20
                name: "cc40/image/main/btn_" + (modelData.action === "info" ? "user_guide"
                    : modelData.action !== "full" ? modelData.action
                    : root.fullScreen ? "collapse" : "fullscreen") + ".png"
            }
            Tap {
                id: button
                anchors.fill: parent
                onClicked: {
                    if (modelData.action === "info") root.info()
                    else if (modelData.action === "minimize") root.window.showMinimized()
                    else if (modelData.action === "close") root.window.close()
                    else root.window.visibility = root.fullScreen ? Window.Windowed : Window.FullScreen
                }
            }
        }
    }

    Repeater {
        model: [
            { at: 45, icon: "btn_system" },
            { at: 123, icon: "btn_led" },
            { at: 200, icon: "btn_flexicharger" }
        ]
        Item {
            readonly property bool current: root.page === index
            x: modelData.at
            y: 47
            width: 36
            height: 36
            Art {
                x: -21
                y: -7
                width: 78
                height: 50
                visible: parent.current
                name: "cc40/image/main/btn_menu_selected.png"
                tint: "00ccff"
            }
            Art {
                width: 36
                height: 36
                name: "cc40/image/main/" + modelData.icon + ".png"
                tint: parent.current ? "00ccff" : ""
            }
            Tap { anchors.fill: parent; onClicked: root.picked(index) }
        }
    }
}
