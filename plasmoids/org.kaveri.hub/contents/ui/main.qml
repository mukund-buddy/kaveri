import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.kirigami as Kirigami
import org.kde.plasma.private.mpris as Mpris

PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    implicitWidth: 420
    implicitHeight: 204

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

    Mpris.Mpris2Model {
        id: mprisModel
    }

    readonly property var player: mprisModel.currentPlayer
    readonly property bool hasPlayer: player !== null && player !== undefined
    readonly property bool isPlaying: hasPlayer && player.playbackStatus === Mpris.PlaybackStatus.Playing

    P5Support.DataSource {
        id: execSource
        engine: "executable"
        onNewData: (src, data) => disconnectSource(src)
    }

    function launch(cmd) {
        execSource.connectSource("setsid " + cmd + " >/dev/null 2>&1 &")
    }

    fullRepresentation: Item {
        implicitWidth: 420
        implicitHeight: 204
        Layout.minimumWidth: 380
        Layout.minimumHeight: 204
        Layout.preferredWidth: 420
        Layout.preferredHeight: 204

        Rectangle {
            anchors.fill: parent
            radius: 14
            color: root.cSurface
            border.width: 1
            border.color: root.cBorder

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
                anchors.margins: 18
                spacing: 12

                // Now Playing Media Strip
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 68
                    radius: 10
                    color: root.cSurface2
                    border.width: 1
                    border.color: root.isPlaying ? root.cAccent : root.cBorder

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 12

                        // Art or subtle disc emblem
                        Rectangle {
                            width: 46
                            height: 46
                            radius: 8
                            color: root.cSurface3
                            border.width: 1
                            border.color: root.cBorder
                            clip: true

                            Image {
                                anchors.fill: parent
                                source: root.hasPlayer && root.player.artUrl ? root.player.artUrl : ""
                                fillMode: Image.PreserveAspectCrop
                                visible: status === Image.Ready
                                asynchronous: true
                            }

                            Kirigami.Icon {
                                anchors.centerIn: parent
                                width: 22
                                height: 22
                                source: root.isPlaying ? "media-playback-start" : "audio-x-generic"
                                color: root.cHi
                                visible: !(root.hasPlayer && root.player.artUrl)
                            }
                        }

                        // Track & Artist
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2

                            Text {
                                text: root.hasPlayer
                                      ? (root.player.track || root.player.identity || "Active Media")
                                      : "Quiet Desk"
                                color: root.cBright
                                font.family: "IBM Plex Sans"
                                font.pixelSize: 13
                                font.weight: Font.Medium
                                Layout.fillWidth: true
                                elide: Text.ElideRight
                            }

                            Text {
                                text: root.hasPlayer
                                      ? ((root.player.artist ? root.player.artist + " · " : "") + (root.player.identity || "Media"))
                                      : "No audio or video playing right now"
                                color: root.cSecondary
                                font.family: "IBM Plex Sans"
                                font.pixelSize: 11
                                Layout.fillWidth: true
                                elide: Text.ElideRight
                            }
                        }

                        // Controls
                        Row {
                            spacing: 4
                            visible: root.hasPlayer

                            Rectangle {
                                width: 28
                                height: 28
                                radius: 14
                                color: prevArea.containsMouse ? root.cSurface3 : "transparent"
                                opacity: root.hasPlayer && root.player.canGoPrevious ? 1.0 : 0.35
                                Text {
                                    anchors.centerIn: parent
                                    text: "⏮"
                                    color: root.cText
                                    font.pixelSize: 12
                                }
                                MouseArea {
                                    id: prevArea
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: if (root.hasPlayer && root.player.canGoPrevious) root.player.Previous()
                                }
                            }

                            Rectangle {
                                width: 32
                                height: 32
                                radius: 16
                                color: playArea.containsMouse ? root.cAccent : root.cSelection
                                border.width: 1
                                border.color: root.cHi
                                Text {
                                    anchors.centerIn: parent
                                    text: root.isPlaying ? "⏸" : "▶"
                                    color: root.cBright
                                    font.pixelSize: 12
                                }
                                MouseArea {
                                    id: playArea
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: if (root.hasPlayer) root.player.PlayPause()
                                }
                            }

                            Rectangle {
                                width: 28
                                height: 28
                                radius: 14
                                color: nextArea.containsMouse ? root.cSurface3 : "transparent"
                                opacity: root.hasPlayer && root.player.canGoNext ? 1.0 : 0.35
                                Text {
                                    anchors.centerIn: parent
                                    text: "⏭"
                                    color: root.cText
                                    font.pixelSize: 12
                                }
                                MouseArea {
                                    id: nextArea
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: if (root.hasPlayer && root.player.canGoNext) root.player.Next()
                                }
                            }
                        }
                    }
                }

                // Quick Launchers + Session Row
                RowLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    spacing: 8

                    Repeater {
                        model: [
                            { title: "Terminal", icon: "utilities-terminal", cmd: "konsole" },
                            { title: "Files", icon: "org.kde.dolphin", cmd: "dolphin" },
                            { title: "Browser", icon: "internet-web-browser", cmd: "sh -c 'b=$(xdg-settings get default-web-browser 2>/dev/null); if [ -n \"$b\" ]; then gtk-launch \"$b\" 2>/dev/null || kioclient exec \"applications:$b\" 2>/dev/null; else xdg-open about:blank; fi'" },
                            { title: "Notes", icon: "accessories-text-editor", cmd: "kate" },
                            { title: "Settings", icon: "preferences-system", cmd: "systemsettings" },
                            { title: "Lock", icon: "system-lock-screen", cmd: "loginctl lock-session" }
                        ]
                        delegate: Rectangle {
                            required property var modelData
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            radius: 10
                            color: tileArea.containsMouse ? root.cSelection : root.cSurface2
                            border.width: 1
                            border.color: tileArea.containsMouse ? root.cAccent : root.cBorder

                            ColumnLayout {
                                anchors.centerIn: parent
                                spacing: 5

                                Kirigami.Icon {
                                    Layout.alignment: Qt.AlignHCenter
                                    width: 24
                                    height: 24
                                    source: modelData.icon
                                }

                                Text {
                                    Layout.alignment: Qt.AlignHCenter
                                    text: modelData.title
                                    color: tileArea.containsMouse ? root.cBright : root.cText
                                    font.family: "IBM Plex Sans"
                                    font.pixelSize: 10
                                    font.weight: Font.Medium
                                }
                            }

                            MouseArea {
                                id: tileArea
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.launch(modelData.cmd)
                            }
                        }
                    }
                }
            }
        }
    }
}
