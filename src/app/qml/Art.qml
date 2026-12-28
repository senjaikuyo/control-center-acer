import QtQuick

// A picture from the extracted artwork, optionally repainted in one colour.
Image {
    property string name
    property string tint: ""
    source: "image://art/" + (tint || "-") + "/" + name
    smooth: true
    mipmap: true
}
