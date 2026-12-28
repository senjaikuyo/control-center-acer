import QtQuick

Item {
    id: page
    width: 1920
    height: 1080

    readonly property var s: backend.state
    readonly property bool ready: s.helper === true && s.kbZones > 0
    readonly property int level: s.kbLevel || 0

    // The colours of the bar, with where each starts in the 1920 pixel picture.
    readonly property var colors: [
        [0, "00ffc8"], [180, "00ff7f"], [300, "00ff00"], [420, "3fff00"], [540, "7fff00"],
        [660, "ffff00"], [780, "ff7f3f"], [900, "ff7f00"], [1020, "ff0000"], [1140, "ff007f"],
        [1260, "ff00c8"], [1380, "7f00c8"], [1500, "0000c8"], [1620, "007fc8"], [1740, "3f7f7f"]
    ]
    // Where the 1920 pixel wide bar picture is drawn. It is trimmed at both ends.
    readonly property real barLeft: 17.5
    readonly property real barScale: 0.975

    function channel(hex, index) { return parseInt(hex.substr(index * 2, 2), 16) }
    function edge(index) {
        var at = barLeft + barScale * (index < colors.length ? colors[index][0] : 1920)
        return Math.max(32, Math.min(1887, at))
    }

    // The bar colour closest to what the keyboard shows.
    readonly property int chosen: {
        if (!s.kbColor) return -1
        var best = -1, distance = 1e9
        for (var i = 0; i < colors.length; i++) {
            var sum = 0
            for (var c = 0; c < 3; c++) sum += Math.pow(channel(colors[i][1], c) - s.kbColor[c], 2)
            if (sum < distance) { distance = sum; best = i }
        }
        return best
    }
    // The drawing of the keyboard takes the colour, dimmed by the brightness.
    readonly property string lit: {
        if (!s.kbColor || level === 0) return "323232"
        var result = ""
        for (var c = 0; c < 3; c++) {
            var value = Math.round(s.kbColor[c] * (0.35 + 0.65 * level / 4))
            result += (value < 16 ? "0" : "") + value.toString(16)
        }
        return result
    }

    function pickColor(index) {
        var hex = colors[index][1]
        backend.act("keyboard", { color: [channel(hex, 0), channel(hex, 1), channel(hex, 2)] })
    }
    function sendTimer(enabled) {
        var seconds = Number(hours.value) * 3600 + Number(minutes.value) * 60 + Number(secs.value)
        backend.act("sleep", { enabled: enabled, seconds: Math.max(5, Math.min(359999, seconds)) })
    }

    // A click outside a timer box finishes typing in it.
    MouseArea { anchors.fill: parent; onPressed: page.forceActiveFocus() }

    Txt { lx: 111; cy: 132; size: 30; text: "LED Keyboard" }
    Check { x: 323; y: 171; text: "Override Boot Effect"; available: false }
    Art { x: 627; y: 234; width: 611; height: 308; name: "kbled/image/ic_keyboard_small_on.png"; tint: page.lit }
    Txt {
        cx: 932
        cy: 590
        color: "#8a8a8a"
        visible: page.s.helper === true && !page.ready
        text: "No RGB keyboard backlight was found."
    }

    // Colour bar
    Item {
        x: 32
        y: 665
        width: 1855
        height: 86
        clip: true
        Art { x: page.barLeft - 32; width: 1872; name: "kbled/image/style1/bg_bar_color_15.png" }
        Art { x: page.barLeft - 32; y: 6; width: 1872; height: 6; name: "kbled/image/style1/bar_slider_color_15.png" }
    }
    Canvas {
        y: 663
        width: 1920
        height: 17
        property int index: page.chosen
        onIndexChanged: requestPaint()
        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            if (index < 0) return
            var a = page.edge(index), b = page.edge(index + 1)
            ctx.fillStyle = "#" + page.colors[index][1]
            ctx.moveTo(a + 10, 0)
            ctx.lineTo(b + 11, 0)
            ctx.lineTo(b, 16)
            ctx.lineTo(a - 2, 16)
            ctx.fill()
        }
    }
    Art {
        x: page.chosen < 0 ? 0 : (page.edge(page.chosen) + page.edge(page.chosen + 1)) / 2 - 10
        y: 675
        visible: page.chosen >= 0
        name: "kbled/image/style1/handle_slider.png"
    }
    MouseArea {
        y: 655
        width: 1920
        height: 45
        enabled: page.ready
        cursorShape: Qt.PointingHandCursor
        onClicked: mouse => {
            for (var i = page.colors.length - 1; i >= 0; i--)
                if (mouse.x >= page.edge(i)) { page.pickColor(i); return }
        }
    }

    // Effects
    Repeater {
        model: {
            var list = [
                { key: "custom", label: "Static", art: "per_key_effect/btn_per_key_effect_static_" },
                { key: "breathe", label: "Breathe", art: "led_mode_effect/btn_led_effect_breath_" }
            ]
            if (page.s.kbHardware)
                ["cycle", "dance", "flash", "random_color", "tempo", "wave"].forEach(function (key) {
                    var name = key === "random_color" ? "random" : key
                    list.push({ key: key, label: name.charAt(0).toUpperCase() + name.slice(1),
                                art: "led_mode_effect/btn_led_effect_" + name + "_" })
                })
            return list
        }
        Item {
            readonly property bool current: page.s.kbEffect === modelData.key
            x: 52 + index * 65
            y: 753
            width: 62
            height: 62
            Glow { x: 2; y: -20; width: 62; height: 109; visible: parent.current }
            Art {
                name: "kbled/image/page_leddevice/" + modelData.art
                    + (parent.current ? "selected.png" : "normal.png")
                tint: parent.current ? "00ccff" : ""
            }
            Txt { cx: 457 - parent.x; cy: 106; text: modelData.label; visible: parent.current }
            Tap {
                anchors.fill: parent
                enabled: page.ready
                onClicked: backend.act("keyboard", { effect: modelData.key })
            }
        }
    }
    Repeater {
        model: 90
        Rectangle {
            x: 54 + index * 9
            y: 859
            width: 5
            height: 1
            visible: x < 414 || (x > 498 && x < 858)
            color: "#5a5a5a"
        }
    }
    Repeater {
        model: 26
        Rectangle { x: 883; y: 737 + index * 9; width: 2; height: 5; color: "#5a5a5a" }
    }

    // Sleep timer
    Art { x: 960; y: 760; name: "kbled/image/style1/ic_timer.png" }
    Txt { lx: 990; cy: 773; size: 22; text: "Keyboard Sleep timer" }
    Check {
        x: 997; y: 817
        text: "Disable"
        available: page.s.helper === true
        checked: page.s.sleepEnabled === false
        onClicked: page.sendTimer(false)
    }
    Check {
        x: 1122; y: 817
        text: "Enable"
        available: page.s.helper === true
        checked: page.s.sleepEnabled === true
        onClicked: page.sendTimer(true)
    }
    TimeBox { id: hours; x: 1245; y: 811; unit: "H"; current: Math.floor((page.s.sleepSeconds || 30) / 3600); max: 99; onEdited: page.sendTimer(page.s.sleepEnabled === true) }
    TimeBox { id: minutes; x: 1379; y: 811; unit: "M"; current: Math.floor((page.s.sleepSeconds || 30) / 60) % 60; max: 59; onEdited: page.sendTimer(page.s.sleepEnabled === true) }
    TimeBox { id: secs; x: 1513; y: 811; unit: "S"; current: (page.s.sleepSeconds || 30) % 60; max: 59; onEdited: page.sendTimer(page.s.sleepEnabled === true) }
    Txt { cx: 1367; cy: 832; size: 24; text: ":" }
    Txt { cx: 1501; cy: 832; size: 24; text: ":" }

    // Brightness
    Art { x: 963; y: 895; name: "kbled/image/style1/ic_brightness.png" }
    Txt { lx: 998; cy: 909; text: "Brightness" }
    LevelSlider {
        x: 1010
        y: 926
        width: 333
        to: 4
        ticks: 4
        value: page.level
        available: page.ready
        handle: "kbled/image/style1/handle_slider.png"
        onPicked: chosen => backend.act("keyboard", { level: chosen })
    }
    Repeater {
        model: ["OFF", "1", "2", "3", "4"]
        Txt { cx: index === 0 ? 1002 : 1010 + index * 83.25; cy: 967; text: modelData }
    }
}
