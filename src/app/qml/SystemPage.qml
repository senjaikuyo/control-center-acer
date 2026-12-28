import QtQuick

Item {
    id: page
    width: 1920
    height: 1080

    readonly property var s: backend.state
    property bool gpuView: false
    property bool fanPanel: false
    readonly property string art: "cc40/image/style_1/system/"
    readonly property var modes: [
        { key: "performance", label: "Performance", at: 739, color: "ffbc00" },
        { key: "entertainment", label: "Entertainment", at: 900, color: "00ccff" },
        { key: "power_saving", label: "Power Saving", at: 1061, color: "50f000" },
        { key: "quiet", label: "Quiet", at: 1222, color: "3d938d" }
    ]
    readonly property string accent: {
        for (var i = 0; i < modes.length; i++)
            if (modes[i].key === s.powerMode) return modes[i].color
        return "00ccff"
    }
    readonly property int clock: (gpuView ? s.gpuClock : s.cpuClock) || 0
    readonly property int temp: (gpuView ? s.gpuTemp : s.cpuTemp) || 0

    function show(value) { return value === undefined || value === null ? "--" : value }
    function fan(list, index) { return list && list.length > index ? show(list[index]) : "--" }

    // What a custom setting starts from: the saved speeds, else the current ones.
    function customSpeeds() {
        var source = s.fanSpeeds || s.fanPercent || []
        var result = []
        for (var i = 0; i < Math.max(1, s.fanCount || 1); i++)
            result.push(Math.max(25, Math.min(100, source[i] ?? 50)))
        return result
    }
    function chooseFan(mode) {
        if (mode !== "custom") {
            fanPanel = false
            backend.act("fan", { mode: mode })
        } else if (s.fanMode !== "custom") {
            fanPanel = true
            backend.act("fan", { mode: mode, speeds: customSpeeds() })
        } else {
            fanPanel = !fanPanel
        }
    }

    // Names, clocks and temperatures
    Txt { lx: 68; cy: 133; size: 30; text: "System" }
    Txt { lx: 70; cy: 182; text: page.s.cpuName || "" }
    Txt { lx: 70; cy: 215; text: page.s.gpuName || "" }

    Txt { rx: 207; cy: 310; size: 48; digits: true; text: page.show(page.s.cpuClock) }
    Txt { lx: 212; cy: 319; size: 16; text: "MHz" }
    Txt { lx: 114; cy: 345; color: "#00ccff"; text: "CPU clock speed" }
    Txt { lx: 278; cy: 308; size: 48; digits: true; text: page.show(page.s.cpuTemp) }
    Txt { lx: 345; cy: 317; size: 16; text: "°C" }
    Txt { lx: 268; cy: 345; color: "#00ccff"; text: "Temperature" }

    Txt { rx: 207; cy: 405; size: 48; digits: true; text: page.s.gpuAsleep ? "0" : page.show(page.s.gpuClock) }
    Txt { lx: 212; cy: 415; size: 16; text: "MHz" }
    Txt { lx: 114; cy: 441; color: "#00ccff"; text: "GPU clock speed" }
    Txt { lx: 278; cy: 405; size: 48; digits: true; text: page.s.gpuAsleep ? "OFF" : page.show(page.s.gpuTemp) }
    Txt { lx: 350; cy: 414; size: 16; text: "°C"; visible: !page.s.gpuAsleep }
    Txt { lx: 268; cy: 442; color: "#00ccff"; text: "Temperature" }

    Txt { lx: 67; cy: 594; size: 20; text: "CPU usage" }
    Txt { rx: 481; cy: 592; size: 22; text: page.show(page.s.cpuUsage) }
    Txt { lx: 495; cy: 593; text: "%" }
    Stripes { x: 67; y: 612; value: page.s.cpuUsage || 0 }
    Txt { lx: 67; cy: 667; size: 20; text: "GPU usage" }
    Txt { rx: 481; cy: 667; size: 22; text: page.s.gpuAsleep ? "0" : page.show(page.s.gpuUsage) }
    Txt { lx: 495; cy: 668; text: "%" }
    Stripes { x: 67; y: 687; value: page.s.gpuUsage || 0 }

    // Main dial: clock speed on the left, temperature on the right. The
    // pictures are drawn at 96% of their size, around the centre (960, 435).
    Art { x: 640.8; y: 115.8; width: 638.4; height: 638.4; name: page.art + "bg_main_gauge_stripes.png"; tint: page.accent }
    Art { x: 626; y: 248; width: 668; height: 374; name: page.art + "bg_main_gauge.png" }
    Art {
        x: 638.9
        y: 365.2
        width: 388.8
        height: 140.2
        name: page.art + "pointer_main_gauge.png"
        tint: page.accent
        transform: Rotation {
            origin.x: 321.1
            origin.y: 69.8
            angle: -34 + Math.min(7000, page.clock) * 68 / 7000
            Behavior on angle { NumberAnimation { duration: 400 } }
        }
    }
    Art { x: 898.5; y: 373.5; width: 123; height: 123; name: page.art + "bg_main_gauge_ring.png" }
    Txt { cx: 960; cy: 436; size: 36; text: page.gpuView ? "GPU" : "CPU" }
    Tap { x: 904; y: 379; width: 112; height: 112; onClicked: page.gpuView = !page.gpuView }
    Item {
        x: 960
        y: 435
        visible: page.temp > 0
        rotation: 34 - Math.min(100, page.temp) * 0.68
        Behavior on rotation { NumberAnimation { duration: 400 } }
        Txt { lx: 234; cy: -1; size: 22; text: page.temp }
        Txt { lx: 267; cy: 0; size: 16; text: "°C" }
        Art { x: 292; y: -11; width: 22; height: 22; name: page.art + "pointer_temp.png" }
    }
    Art { x: 465; y: 409; name: page.art + "ic_clock.png" }
    Txt { lx: 524; cy: 437; text: "Clock speed" }
    Art { x: 1286; y: 409; name: page.art + "ic_temperature.png" }
    Txt { lx: 1334; cy: 433; text: "Temperature" }
    Txt { lx: 705; cy: 623; text: "x1000 MHz" }

    // Power modes
    Repeater {
        model: page.modes
        Item {
            readonly property bool current: page.s.powerMode === modelData.key
            x: modelData.at - 76
            y: 99
            width: 151
            height: 60
            Art {
                x: 3
                y: 11
                width: 155
                height: 47
                visible: parent.current
                name: page.art + "btn_main_function_selected.png"
                tint: modelData.color
            }
            Txt {
                cx: 76
                cy: 30
                size: 24
                text: modelData.label
                color: parent.current ? "#" + modelData.color : "#5f5f5f"
            }
            Tap {
                anchors.fill: parent
                enabled: page.s.helper === true
                onClicked: backend.act("power", modelData.key)
            }
        }
    }

    // Fan speed control
    Art { x: 1440; y: 256; width: 46; height: 46; name: page.art + "ic_fan.png" }
    Txt { lx: 1497; cy: 280; size: 24; text: "FAN speed control" }
    Art { x: 1443; y: 328; width: 37; height: 37; name: page.art + "btn_arrow_left.png"; tint: page.s.fanMode === "auto" ? "" : "5f5f5f" }
    Art { x: 1443; y: 393; width: 37; height: 37; name: page.art + "btn_arrow_left.png"; tint: page.s.fanMode === "custom" ? "" : "5f5f5f" }
    Tap { x: 1442; y: 396; width: 38; height: 34; enabled: page.s.fanMode === "custom"; onClicked: page.fanPanel = !page.fanPanel }
    Repeater {
        model: [
            { key: "auto", label: "Automatic", at: 347 },
            { key: "max", label: "Maximum", at: 375 },
            { key: "custom", label: "Custom", at: 412 }
        ]
        Item {
            x: 1484
            y: modelData.at - 14
            width: 150
            height: 28
            Txt {
                cy: 14
                size: 22
                text: modelData.label
                color: page.s.fanMode === modelData.key ? "#00ccff" : "#5f5f5f"
            }
            Tap {
                anchors.fill: parent
                enabled: page.s.helper === true
                onClicked: page.chooseFan(modelData.key)
            }
        }
    }
    Column {
        x: 1662
        y: 352
        spacing: 4
        Repeater { model: 31; Rectangle { width: 2; height: 2; color: "#cccccc" } }
    }
    Txt { rx: 1824; cy: 363; size: 48; digits: true; text: page.fan(page.s.fanRpm, 0) }
    Txt { lx: 1826; cy: 373; text: "RPM" }
    Txt { cx: 1744; cy: 402; color: "#00ccff"; text: "CPU fan speed" }
    Txt { lx: 1417; cy: 591; text: "CPU FAN" }
    Txt { rx: 1822; cy: 591; size: 22; text: page.fan(page.s.fanPercent, 0) }
    Txt { lx: 1826; cy: 591; text: "%" }
    Stripes { x: 1420; y: 612; value: page.s.fanPercent ? page.s.fanPercent[0] || 0 : 0 }
    Item {
        visible: page.s.fanCount !== 1
        Txt { rx: 1824; cy: 469; size: 48; digits: true; text: page.fan(page.s.fanRpm, 1) }
        Txt { lx: 1826; cy: 480; text: "RPM" }
        Txt { cx: 1742; cy: 509; color: "#00ccff"; text: "GPU fan speed" }
        Txt { lx: 1417; cy: 668; text: "GPU FAN" }
        Txt { rx: 1822; cy: 668; size: 22; text: page.fan(page.s.fanPercent, 1) }
        Txt { lx: 1826; cy: 668; text: "%" }
        Stripes { x: 1420; y: 687; value: page.s.fanPercent ? page.s.fanPercent[1] || 0 : 0 }
    }
    Txt {
        lx: 1448
        cy: 550
        size: 16
        color: "#ff5050"
        visible: page.s.thermal === true
        text: "Too hot: fans are automatic for now."
    }

    BottomStrip { x: 0; y: 0 }

    // Custom fan speeds, drawn over the dial like the original settings panel
    Rectangle {
        visible: page.fanPanel && page.s.fanMode === "custom"
        x: 515
        y: 168
        width: 923
        height: 535
        color: "black"
        border.color: "white"
        MouseArea { anchors.fill: parent }
        Rectangle { y: 35; width: parent.width; height: 1; color: "white" }
        Txt { lx: 10; cy: 18; size: 24; text: "Custom fan setting" }
        Art { x: 883; y: 5; name: page.art + "btn_arrow_left.png" }
        Tap { x: 873; width: 50; height: 35; onClicked: page.fanPanel = false }
        Repeater {
            model: page.s.fanCount || 1
            Item {
                y: 130 + index * 150
                Txt { lx: 180; cy: 0; size: 24; text: index === 0 ? "CPU fan" : index === 1 ? "GPU fan" : "Fan " + (index + 1) }
                Txt { rx: 700; cy: 0; size: 24; text: slider.shown + " %" }
                LevelSlider {
                    id: slider
                    x: 180
                    y: 30
                    width: 520
                    from: 25
                    to: 100
                    ticks: 15
                    value: page.customSpeeds()[index] ?? 50
                    onPicked: chosen => {
                        var speeds = page.customSpeeds()
                        speeds[index] = chosen
                        backend.act("fan", { mode: "custom", speeds: speeds })
                    }
                }
                Txt { lx: 180; cy: 84; text: "25" }
                Txt { rx: 700; cy: 84; text: "100" }
            }
        }
        Txt {
            cx: 445
            cy: 500
            color: "#8a8a8a"
            text: "Above 90 °C the fans run automatically until they cool below 80 °C."
        }
    }
}
