import QtQuick

// The soft cyan light behind a selected button.
Rectangle {
    gradient: Gradient {
        orientation: Gradient.Horizontal
        GradientStop { position: 0.0; color: "transparent" }
        GradientStop { position: 0.5; color: "#3000a8d8" }
        GradientStop { position: 1.0; color: "transparent" }
    }
}
