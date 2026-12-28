import QtQuick
import QtQuick.Window

// Everything is drawn on a 1920x1080 stage, the size of the original, and the
// stage is scaled to fit the window.
Window {
    id: window
    width: 1280
    height: 720
    minimumWidth: 960
    minimumHeight: 540
    visibility: Window.FullScreen
    flags: Qt.Window | Qt.FramelessWindowHint
    color: "black"
    title: "Control Center"

    property int page: 0
    property bool showInfo: false

    Shortcut { sequence: "Escape"; onActivated: window.visibility = Window.Windowed }

    Item {
        id: stage
        width: 1920
        height: 1080
        anchors.centerIn: parent
        scale: Math.min(window.width / width, window.height / height)

        SystemPage { visible: window.page === 0 }
        KeyboardPage { visible: window.page === 1 }
        ChargerPage { visible: window.page === 2 }

        TitleBar {
            window: window
            page: window.page
            onPicked: index => window.page = index
            onInfo: window.showInfo = !window.showInfo
        }

        Rectangle {
            visible: window.showInfo
            x: 1280
            y: 48
            width: 620
            height: info.height + 32
            color: "#101010"
            border.color: "#00ccff"
            Text {
                id: info
                x: 16
                y: 16
                width: parent.width - 32
                wrapMode: Text.WordWrap
                color: "white"
                font.family: uiFont
                font.pixelSize: 17 * fontScale
                text: (backend.state.helper ? "Helper: connected."
                        : "Helper: " + (backend.state.helperError || "not connected"))
                    + "\n\nNot available on Linux: Swap Win-Fn, Override Boot Effect."
                    + "\nFan RPM needs the ec_sys kernel module."
                    + "\nPress Esc to leave full screen."
            }
        }

        Txt {
            cx: 960
            cy: 1058
            color: "#ffb020"
            visible: backend.state.helper === false
            text: "The helper is not running. Install it with: sudo ./packaging/install-helper.sh"
        }
        Txt { id: toast; cx: 960; cy: 1032; color: "#ff5050"; visible: hide.running }
        Timer { id: hide; interval: 6000 }
        Connections {
            target: backend
            function onFailed(message) { toast.text = message; hide.restart() }
        }
    }
}
