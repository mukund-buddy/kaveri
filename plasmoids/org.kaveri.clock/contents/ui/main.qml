import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore

PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    implicitWidth: 420
    implicitHeight: 236

    // Kaveri tokens
    readonly property color cSurface: "#E0181D1A"
    readonly property color cSurface2: "#252a27"
    readonly property color cSurface3: "#2c322e"
    readonly property color cBorder: "#363c38"
    readonly property color cBorderHi: "#494f4b"
    readonly property color cText: "#c5cdc8"
    readonly property color cSecondary: "#939a96"
    readonly property color cBright: "#e1e6e3"
    readonly property color cAccent: "#56957d"
    readonly property color cHi: "#90bdaa"
    readonly property color cSelection: "#2f453c"
    readonly property color cWarn: "#c79d59"

    property date now: new Date()
    property bool focusMode: false
    property int focusDurationSec: 25 * 60
    property int focusRemainingSec: 25 * 60
    property bool focusRunning: false

    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: {
            root.now = new Date()
            if (root.focusRunning) {
                if (root.focusRemainingSec > 0) {
                    root.focusRemainingSec -= 1
                } else {
                    root.focusRunning = false
                }
            }
        }
    }

    function greetingText() {
        const h = root.now.getHours()
        let base = "Quiet night"
        if (h >= 5 && h < 12) base = "Good morning"
        else if (h >= 12 && h < 17) base = "Good afternoon"
        else if (h >= 17 && h < 21) base = "Good evening"
        const who = (Plasmoid.configuration.greetingName || "").trim()
        return who ? (base + ", " + who) : base
    }

    function dayPhase() {
        const h = root.now.getHours()
        if (h >= 5 && h < 8) return "Dawn"
        if (h >= 8 && h < 12) return "Morning"
        if (h >= 12 && h < 17) return "Afternoon"
        if (h >= 17 && h < 20) return "Dusk"
        return "Night"
    }

    function formattedMainTime() {
        const h24 = root.now.getHours()
        const m = String(root.now.getMinutes()).padStart(2, "0")
        if (Plasmoid.configuration.use24Hour) {
            return String(h24).padStart(2, "0") + ":" + m
        }
        const h12 = h24 % 12 === 0 ? 12 : h24 % 12
        return String(h12).padStart(2, "0") + ":" + m
    }

    function formattedAmPm() {
        return root.now.getHours() >= 12 ? "PM" : "AM"
    }

    function formattedSeconds() {
        return ":" + String(root.now.getSeconds()).padStart(2, "0")
    }

    function formatMMSS(sec) {
        const m = Math.floor(sec / 60)
        const s = sec % 60
        return String(m).padStart(2, "0") + ":" + String(s).padStart(2, "0")
    }

    readonly property real dayProgress: {
        const mins = root.now.getHours() * 60 + root.now.getMinutes()
        return Math.max(0, Math.min(1, mins / 1440))
    }

    fullRepresentation: Item {
        implicitWidth: 420
        implicitHeight: 236
        Layout.minimumWidth: 380
        Layout.minimumHeight: 236
        Layout.preferredWidth: 420
        Layout.preferredHeight: 236

        Rectangle {
            id: card
            anchors.fill: parent
            radius: 14
            color: root.cSurface
            border.width: 1
            border.color: root.cBorder

            // Signature 1px celadon waterline
            Rectangle {
                anchors.top: parent.top
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.leftMargin: 14
                anchors.rightMargin: 14
                height: 1
                color: root.cHi
                opacity: 0.78
            }

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 20
                spacing: 10

                // Header bar
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    Rectangle {
                        width: 7
                        height: 7
                        radius: 3.5
                        color: root.focusRunning ? root.cWarn : root.cHi
                    }

                    Text {
                        text: root.greetingText()
                        color: root.cText
                        font.family: "IBM Plex Sans"
                        font.pixelSize: 13
                        font.weight: Font.Medium
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                    }

                    // Active focus badge when on clock tab
                    Rectangle {
                        visible: !root.focusMode && (root.focusRunning || root.focusRemainingSec < root.focusDurationSec)
                        radius: 6
                        color: root.cSelection
                        border.width: 1
                        border.color: root.cAccent
                        implicitWidth: focusBadgeText.implicitWidth + 12
                        implicitHeight: 22

                        Text {
                            id: focusBadgeText
                            anchors.centerIn: parent
                            text: root.formatMMSS(root.focusRemainingSec)
                            color: root.cHi
                            font.family: "IBM Plex Mono"
                            font.pixelSize: 11
                        }
                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.focusMode = true
                        }
                    }

                    // 12H / 24H pill
                    Rectangle {
                        radius: 6
                        color: root.cSurface2
                        border.width: 1
                        border.color: root.cBorder
                        implicitWidth: 36
                        implicitHeight: 22

                        Text {
                            anchors.centerIn: parent
                            text: Plasmoid.configuration.use24Hour ? "24H" : "12H"
                            color: root.cSecondary
                            font.family: "IBM Plex Mono"
                            font.pixelSize: 10
                        }
                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: Plasmoid.configuration.use24Hour = !Plasmoid.configuration.use24Hour
                        }
                    }

                    // Mode toggle: Clock | Focus
                    Rectangle {
                        radius: 6
                        color: root.cSurface2
                        border.width: 1
                        border.color: root.cBorder
                        implicitWidth: 96
                        implicitHeight: 22

                        Row {
                            anchors.fill: parent
                            anchors.margins: 2
                            spacing: 2

                            Rectangle {
                                width: 45
                                height: 18
                                radius: 4
                                color: !root.focusMode ? root.cSelection : "transparent"
                                Text {
                                    anchors.centerIn: parent
                                    text: "Clock"
                                    color: !root.focusMode ? root.cHi : root.cSecondary
                                    font.family: "IBM Plex Sans"
                                    font.pixelSize: 10
                                    font.weight: Font.Medium
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: root.focusMode = false
                                }
                            }
                            Rectangle {
                                width: 45
                                height: 18
                                radius: 4
                                color: root.focusMode ? root.cSelection : "transparent"
                                Text {
                                    anchors.centerIn: parent
                                    text: "Focus"
                                    color: root.focusMode ? root.cHi : root.cSecondary
                                    font.family: "IBM Plex Sans"
                                    font.pixelSize: 10
                                    font.weight: Font.Medium
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: root.focusMode = true
                                }
                            }
                        }
                    }
                }

                // CLOCK VIEW
                ColumnLayout {
                    visible: !root.focusMode
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    spacing: 6

                    Item { Layout.fillHeight: true }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10

                        Text {
                            text: root.formattedMainTime()
                            color: root.cBright
                            font.family: "IBM Plex Sans"
                            font.pixelSize: 56
                            font.weight: Font.Light
                            font.letterSpacing: -1.5
                            lineHeight: 0.95
                        }

                        ColumnLayout {
                            Layout.alignment: Qt.AlignBottom
                            Layout.bottomMargin: 8
                            spacing: 3

                            Rectangle {
                                visible: !Plasmoid.configuration.use24Hour
                                radius: 4
                                color: root.cSurface3
                                border.width: 1
                                border.color: root.cBorder
                                implicitWidth: 28
                                implicitHeight: 18
                                Text {
                                    anchors.centerIn: parent
                                    text: root.formattedAmPm()
                                    color: root.cHi
                                    font.family: "IBM Plex Mono"
                                    font.pixelSize: 10
                                    font.weight: Font.Medium
                                }
                            }

                            Text {
                                text: root.formattedSeconds()
                                color: root.cSecondary
                                font.family: "IBM Plex Mono"
                                font.pixelSize: 16
                            }
                        }

                        Item { Layout.fillWidth: true }
                    }

                    Text {
                        text: Qt.formatDate(root.now, "dddd · d MMMM yyyy")
                        color: root.cHi
                        font.family: "IBM Plex Sans"
                        font.pixelSize: 13
                        font.weight: Font.Normal
                        opacity: 0.92
                    }

                    Item { Layout.fillHeight: true }

                    // Solar Horizon Day Progress
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 5

                        RowLayout {
                            Layout.fillWidth: true
                            Text {
                                text: root.dayPhase().toUpperCase() + " · DAY PROGRESS"
                                color: root.cSecondary
                                font.family: "IBM Plex Mono"
                                font.pixelSize: 9
                                font.letterSpacing: 1.0
                            }
                            Item { Layout.fillWidth: true }
                            Text {
                                text: Math.round(root.dayProgress * 100) + "%"
                                color: root.cText
                                font.family: "IBM Plex Mono"
                                font.pixelSize: 10
                            }
                        }

                        Item {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 10

                            Rectangle {
                                anchors.verticalCenter: parent.verticalCenter
                                width: parent.width
                                height: 3
                                radius: 1.5
                                color: root.cSurface3

                                Rectangle {
                                    width: Math.max(4, parent.width * root.dayProgress)
                                    height: parent.height
                                    radius: 1.5
                                    gradient: Gradient {
                                        orientation: Gradient.Horizontal
                                        GradientStop { position: 0.0; color: root.cSelection }
                                        GradientStop { position: 1.0; color: root.cHi }
                                    }
                                }
                            }

                            // glowing sun marker
                            Rectangle {
                                width: 9
                                height: 9
                                radius: 4.5
                                anchors.verticalCenter: parent.verticalCenter
                                x: Math.max(0, Math.min(parent.width - width, parent.width * root.dayProgress - width / 2))
                                color: root.cBright
                                border.width: 2
                                border.color: root.cAccent
                            }
                        }
                    }
                }

                // FOCUS TIMER VIEW
                ColumnLayout {
                    visible: root.focusMode
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    spacing: 10

                    Item { Layout.fillHeight: true }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 14

                        Text {
                            text: root.formatMMSS(root.focusRemainingSec)
                            color: root.focusRemainingSec === 0 ? root.cWarn : root.cBright
                            font.family: "IBM Plex Mono"
                            font.pixelSize: 48
                            font.weight: Font.Light
                        }

                        Item { Layout.fillWidth: true }

                        ColumnLayout {
                            spacing: 6
                            Row {
                                spacing: 6
                                Rectangle {
                                    radius: 8
                                    color: root.focusRunning ? root.cSurface3 : root.cAccent
                                    border.width: 1
                                    border.color: root.focusRunning ? root.cBorderHi : root.cHi
                                    implicitWidth: 74
                                    implicitHeight: 30
                                    Text {
                                        anchors.centerIn: parent
                                        text: root.focusRunning ? "Pause" : (root.focusRemainingSec === 0 ? "Done" : "Start")
                                        color: root.focusRunning ? root.cText : root.cBright
                                        font.family: "IBM Plex Sans"
                                        font.pixelSize: 12
                                        font.weight: Font.Medium
                                    }
                                    MouseArea {
                                        anchors.fill: parent
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: {
                                            if (root.focusRemainingSec === 0) {
                                                root.focusRemainingSec = root.focusDurationSec
                                            }
                                            root.focusRunning = !root.focusRunning
                                        }
                                    }
                                }
                                Rectangle {
                                    radius: 8
                                    color: root.cSurface2
                                    border.width: 1
                                    border.color: root.cBorder
                                    implicitWidth: 56
                                    implicitHeight: 30
                                    Text {
                                        anchors.centerIn: parent
                                        text: "Reset"
                                        color: root.cSecondary
                                        font.family: "IBM Plex Sans"
                                        font.pixelSize: 12
                                    }
                                    MouseArea {
                                        anchors.fill: parent
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: {
                                            root.focusRunning = false
                                            root.focusRemainingSec = root.focusDurationSec
                                        }
                                    }
                                }
                            }
                        }
                    }

                    // Progress bar
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 4
                        radius: 2
                        color: root.cSurface3
                        Rectangle {
                            width: root.focusDurationSec > 0
                                   ? parent.width * (1 - root.focusRemainingSec / root.focusDurationSec)
                                   : 0
                            height: parent.height
                            radius: 2
                            color: root.cHi
                        }
                    }

                    // Presets
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        Repeater {
                            model: [
                                { label: "5m Break", mins: 5 },
                                { label: "15m", mins: 15 },
                                { label: "25m Focus", mins: 25 },
                                { label: "45m Deep", mins: 45 }
                            ]
                            delegate: Rectangle {
                                required property var modelData
                                readonly property bool activePreset: root.focusDurationSec === modelData.mins * 60
                                Layout.fillWidth: true
                                Layout.preferredHeight: 24
                                radius: 6
                                color: activePreset ? root.cSelection : root.cSurface2
                                border.width: 1
                                border.color: activePreset ? root.cAccent : root.cBorder
                                Text {
                                    anchors.centerIn: parent
                                    text: modelData.label
                                    color: activePreset ? root.cHi : root.cSecondary
                                    font.family: "IBM Plex Sans"
                                    font.pixelSize: 11
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: {
                                        root.focusRunning = false
                                        root.focusDurationSec = modelData.mins * 60
                                        root.focusRemainingSec = modelData.mins * 60
                                    }
                                }
                            }
                        }
                    }

                    Item { Layout.fillHeight: true }
                }
            }
        }
    }
}
