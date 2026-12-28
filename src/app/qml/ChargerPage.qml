import QtQuick

Item {
    id: page
    width: 1920
    height: 1080

    readonly property var s: backend.state
    readonly property bool ready: s.helper === true && s.chargeSupported === true
    readonly property var percent: s.batteryPercent
    readonly property bool low: percent !== undefined && percent !== null && percent <= 20
    readonly property string art: "cc40/image/style_1/flexicharger/"
    readonly property var starts: [40, 50, 60, 70, 80, 95]
    readonly property var ends: [60, 70, 80, 90, 100]

    // The stop value must stay above the start value.
    function custom(start, end) {
        if (end <= start)
            end = ends.find(function (value) { return value > start })
        backend.act("charge", { mode: "custom", start: start, end: end })
    }
    function near(list, value, fallback) { return list.indexOf(value) >= 0 ? value : fallback }

    Txt { lx: 61; cy: 125; size: 30; text: "FlexiCharger" }

    Art { x: 305; y: 323; width: 164; height: 252; name: page.art + (page.low ? "ic_battery_poor.png" : "ic_battery_fair.png") }
    Art { x: 352; y: 394; width: 68; height: 105; name: page.art + (page.low ? "ic_battery_ac_poor.png" : "ic_battery_ac_fair.png") }
    Rectangle {
        x: 337
        y: 525
        width: 98
        height: 8
        color: "transparent"
        border.color: page.low ? "#e02000" : "#69d100"
        Rectangle {
            width: parent.width * (page.percent || 0) / 100
            height: parent.height
            color: parent.border.color
        }
    }
    Txt { id: number; lx: 478; cy: 536; size: 48; digits: true; text: page.percent ?? "--" }
    Txt { lx: 557; cy: 543; text: "%" }

    Art { x: 709; y: 143; width: 50; height: 50; name: page.art + "ic_battery_health.png" }
    Txt { lx: 782; cy: 173; size: 24; text: "Battery Charge Options:" }

    Check {
        x: 785; y: 234; size: 24
        text: "Maximum Battery Charge"
        available: page.ready
        checked: page.s.chargeMode === "maximum"
        onClicked: backend.act("charge", { mode: "maximum" })
    }
    Txt { lx: 820; cy: 282; size: 18.6; text: "Constantly charge the battery to 100%" }
    Check {
        x: 785; y: 358; size: 24
        text: "Recommended Battery Charge"
        available: page.ready
        checked: page.s.chargeMode === "recommended"
        onClicked: backend.act("charge", { mode: "recommended" })
    }
    Txt { lx: 820; cy: 407; size: 18.6; text: "Charge the battery when under 70%, stopping at 80%" }
    Check {
        x: 785; y: 494; size: 24
        text: "Custom Battery Charge"
        available: page.ready
        checked: page.s.chargeMode === "custom"
        onClicked: page.custom(page.near(page.starts, page.s.chargeStart, 70),
                               page.near(page.ends, page.s.chargeEnd, 80))
    }
    Txt {
        lx: 820
        cy: 562
        color: "#ffb020"
        visible: page.s.helper === true && page.s.chargeSupported === false
        text: "This firmware does not offer charge limits."
    }

    Item {
        visible: page.s.chargeMode === "custom" && page.ready
        z: 1
        Art { x: 829; y: 539; width: 38; height: 38; name: page.art + "ic_charge_threshold.png" }
        Txt { lx: 888; cy: 562; size: 18.6; text: "Set the start and stop charge threshold" }
        Txt { lx: 888; cy: 614; size: 18.6; text: "Start charging when capacity is under:" }
        Txt { lx: 888; cy: 716; size: 18.6; text: "Stop charging when capacity reaches:" }
        Choice {
            x: 907
            y: 747
            values: page.ends.filter(function (value) { return value > page.s.chargeStart })
            value: page.s.chargeEnd
            onPicked: chosen => page.custom(page.s.chargeStart, chosen)
        }
        Choice {
            x: 907
            y: 644
            values: page.starts
            value: page.s.chargeStart
            onPicked: chosen => page.custom(chosen, page.s.chargeEnd)
        }
    }
}
