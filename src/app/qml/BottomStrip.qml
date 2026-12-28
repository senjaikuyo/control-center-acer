import QtQuick

// Memory, preferences and configuration: one strip that scrolls sideways.
Item {
    id: strip
    width: 1920
    height: 1080

    readonly property var s: backend.state
    readonly property string art: "cc40/image/style_1/system/"
    readonly property int range: 91
    property real offset: 0
    property string mode: "night"

    function scrollTo(value) { offset = Math.max(0, Math.min(range, value)) }
    function known(key) { return s[key] === true || s[key] === false }

    Item {
        x: 67
        y: 736
        width: 1795
        height: 224
        clip: true

        WheelHandler {
            onWheel: event => strip.scrollTo(strip.offset - (event.angleDelta.y + event.angleDelta.x) / 4)
        }

        Item {
            x: -strip.offset
            width: 1886
            height: 224

            Panel {
                width: 438
                height: 224
                title: "Memory and storage"
                MemGauge { x: 80; y: 114; label: "Memory"; percent: strip.s.memPercent; gigabytes: strip.s.memGB }
                MemGauge { x: 282; y: 114; label: "Storage"; percent: strip.s.diskPercent; gigabytes: strip.s.diskGB }
            }

            Panel {
                x: 450
                width: 986
                height: 224
                title: "Preference"
                Repeater {
                    model: [
                        { key: "winLock", label: "Win key lock", icon: "btn_winkey", at: 56, kind: "switch" },
                        { key: "swap", label: "Swap Win-Fn", icon: "btn_swap", at: 165, kind: "none" },
                        { key: "fnLock", label: "Fn-key Lock", icon: "btn_fn", at: 276, kind: "switch" },
                        { key: "touchpad", label: "Touch Pad", icon: "btn_touchpad", at: 384, kind: "switch" },
                        { key: "camera", label: "Camera", icon: "btn_ccd", at: 494, kind: "switch" },
                        { key: "airplane", label: "Airplane", icon: "btn_airplane", at: 604, kind: "switch" },
                        { key: "caps", label: "Caps Lock", icon: "btn_caps", at: 712, kind: "light" },
                        { key: "num", label: "Num Lock", icon: "btn_num", at: 823, kind: "light" },
                        { key: "scroll", label: "Scr Lock", icon: "btn_scr", at: 931, kind: "light" }
                    ]
                    Item {
                        readonly property bool on: strip.s[modelData.key] === true
                        readonly property bool available: modelData.kind === "light"
                            || (modelData.kind === "switch" && strip.known(modelData.key))
                        x: modelData.at - 50
                        y: 59
                        width: 100
                        height: 106
                        opacity: available ? 1 : 0.55
                        Glow { anchors.fill: parent; visible: parent.on }
                        Art {
                            x: 24
                            y: 10
                            width: 52
                            height: 52
                            name: strip.art + modelData.icon + ".png"
                            tint: parent.on ? "00ccff" : "5f5f5f"
                        }
                        Txt { cx: 50; cy: 78; text: modelData.label; color: parent.on ? "#00ccff" : "#5f5f5f" }
                        Tap {
                            anchors.fill: parent
                            enabled: modelData.kind === "switch" && parent.available
                            onClicked: backend.act(modelData.key, !parent.on)
                        }
                    }
                }
            }

            Panel {
                id: config
                x: 1449
                width: 437
                height: 224
                title: "Configuration"
                readonly property var level: strip.s[strip.mode]
                readonly property int maximum: strip.mode === "night" ? 10 : 100

                Art {
                    x: 19
                    y: 71
                    width: 25
                    height: 25
                    name: strip.art + (strip.mode === "night" ? "ic_blue_light"
                        : strip.mode === "brightness" ? "ic_brightness" : "ic_volume") + ".png"
                }
                Txt {
                    lx: 49
                    cy: 83
                    text: strip.mode === "night" ? "Blue light filter"
                        : strip.mode === "brightness" ? "Screen brightness" : "Volume"
                }
                LevelSlider {
                    id: slider
                    x: 57
                    y: 107
                    width: 331
                    to: config.maximum
                    value: config.level ?? 0
                    available: config.level !== undefined && config.level !== null
                    onPicked: chosen => backend.act(strip.mode, chosen)
                }
                Txt { cx: 57; cy: 148; text: "0" }
                Txt { cx: 388; cy: 148; text: config.maximum }
                Repeater {
                    model: [
                        { key: "night", icon: "ic_blue_light", at: 149 },
                        { key: "brightness", icon: "ic_brightness", at: 205 },
                        { key: "volume", icon: "ic_volume", at: 261 }
                    ]
                    Art {
                        x: modelData.at
                        y: 188
                        name: strip.art + modelData.icon + ".png"
                        tint: strip.mode === modelData.key ? "00ccff" : "5f5f5f"
                        Tap { anchors.fill: parent; anchors.margins: -8; onClicked: strip.mode = modelData.key }
                    }
                }
            }
        }
    }

    Chevron { x: 82; y: 991; pointsLeft: true }
    Chevron { x: 1830; y: 991 }
    Tap { x: 72; y: 984; width: 36; height: 38; onClicked: strip.scrollTo(strip.offset - strip.range) }
    Tap { x: 1820; y: 984; width: 36; height: 38; onClicked: strip.scrollTo(strip.offset + strip.range) }
    Rectangle {
        x: 108 + strip.offset * (1712 - width) / strip.range
        y: 998
        width: 1614
        height: 16
        color: "#2b2b2b"
        MouseArea {
            anchors.fill: parent
            drag.target: parent
            drag.axis: Drag.XAxis
            drag.minimumX: 108
            drag.maximumX: 108 + 1712 - parent.width
            onPositionChanged: if (drag.active)
                strip.offset = (parent.x - 108) * strip.range / (1712 - parent.width)
        }
    }
}
