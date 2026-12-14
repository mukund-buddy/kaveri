import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore

PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    implicitWidth: 350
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
    readonly property color cError: "#b25f56"

    property var tasks: []

    function loadTasks() {
        try {
            const parsed = JSON.parse(Plasmoid.configuration.tasksJson || "[]")
            if (Array.isArray(parsed)) {
                tasks = parsed
                return
            }
        } catch (e) {}
        tasks = []
    }

    function saveTasks(list) {
        tasks = list
        Plasmoid.configuration.tasksJson = JSON.stringify(list)
    }

    function addTask(txt) {
        const clean = txt.trim()
        if (!clean) return
        const next = tasks.slice()
        next.unshift({ text: clean, done: false })
        saveTasks(next)
    }

    function toggleTask(idx) {
        if (idx < 0 || idx >= tasks.length) return
        const next = tasks.slice()
        next[idx] = { text: next[idx].text, done: !next[idx].done }
        saveTasks(next)
    }

    function removeTask(idx) {
        if (idx < 0 || idx >= tasks.length) return
        const next = tasks.slice()
        next.splice(idx, 1)
        saveTasks(next)
    }

    function doneCount() {
        let c = 0
        for (let i = 0; i < tasks.length; i++) {
            if (tasks[i].done) c++
        }
        return c
    }

    Component.onCompleted: loadTasks()

    fullRepresentation: Item {
        implicitWidth: 350
        implicitHeight: 204
        Layout.minimumWidth: 320
        Layout.minimumHeight: 204
        Layout.preferredWidth: 350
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
                spacing: 10

                // Header
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    Text {
                        text: "DESK NOTES"
                        color: root.cText
                        font.family: "IBM Plex Mono"
                        font.pixelSize: 11
                        font.weight: Font.Medium
                        font.letterSpacing: 1.0
                    }

                    Rectangle {
                        radius: 5
                        color: root.cSurface2
                        border.width: 1
                        border.color: root.cBorder
                        implicitWidth: cntTxt.implicitWidth + 10
                        implicitHeight: 18
                        Text {
                            id: cntTxt
                            anchors.centerIn: parent
                            text: root.doneCount() + "/" + root.tasks.length
                            color: root.cHi
                            font.family: "IBM Plex Mono"
                            font.pixelSize: 10
                        }
                    }

                    Item { Layout.fillWidth: true }

                    // Tasks | Pad switcher
                    Rectangle {
                        radius: 6
                        color: root.cSurface2
                        border.width: 1
                        border.color: root.cBorder
                        implicitWidth: 88
                        implicitHeight: 22

                        Row {
                            anchors.fill: parent
                            anchors.margins: 2
                            spacing: 2

                            Rectangle {
                                width: 41
                                height: 18
                                radius: 4
                                color: Plasmoid.configuration.activeTab === 0 ? root.cSelection : "transparent"
                                Text {
                                    anchors.centerIn: parent
                                    text: "Tasks"
                                    color: Plasmoid.configuration.activeTab === 0 ? root.cHi : root.cSecondary
                                    font.family: "IBM Plex Sans"
                                    font.pixelSize: 10
                                    font.weight: Font.Medium
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: Plasmoid.configuration.activeTab = 0
                                }
                            }
                            Rectangle {
                                width: 41
                                height: 18
                                radius: 4
                                color: Plasmoid.configuration.activeTab === 1 ? root.cSelection : "transparent"
                                Text {
                                    anchors.centerIn: parent
                                    text: "Pad"
                                    color: Plasmoid.configuration.activeTab === 1 ? root.cHi : root.cSecondary
                                    font.family: "IBM Plex Sans"
                                    font.pixelSize: 10
                                    font.weight: Font.Medium
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: Plasmoid.configuration.activeTab = 1
                                }
                            }
                        }
                    }
                }

                // TASKS TAB
                ColumnLayout {
                    visible: Plasmoid.configuration.activeTab === 0
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    spacing: 8

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6

                        Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 28
                            radius: 7
                            color: root.cSurface2
                            border.width: 1
                            border.color: taskInput.activeFocus ? root.cHi : root.cBorder

                            QQC2.TextField {
                                id: taskInput
                                anchors.fill: parent
                                anchors.leftMargin: 8
                                anchors.rightMargin: 8
                                placeholderText: "Add a quick task..."
                                placeholderTextColor: root.cSecondary
                                color: root.cBright
                                font.family: "IBM Plex Sans"
                                font.pixelSize: 11
                                background: Item {}
                                verticalAlignment: Text.AlignVCenter
                                onAccepted: {
                                    root.addTask(text)
                                    text = ""
                                }
                            }
                        }

                        Rectangle {
                            width: 28
                            height: 28
                            radius: 7
                            color: addArea.containsMouse ? root.cAccent : root.cSelection
                            border.width: 1
                            border.color: root.cHi
                            Text {
                                anchors.centerIn: parent
                                text: "+"
                                color: root.cBright
                                font.family: "IBM Plex Mono"
                                font.pixelSize: 14
                            }
                            MouseArea {
                                id: addArea
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: {
                                    root.addTask(taskInput.text)
                                    taskInput.text = ""
                                }
                            }
                        }
                    }

                    ListView {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.minimumHeight: 48
                        Layout.preferredHeight: 96
                        clip: true
                        spacing: 5
                        model: root.tasks

                        delegate: Rectangle {
                            required property var modelData
                            required property int index
                            width: ListView.view.width
                            height: 28
                            radius: 7
                            color: rowHover.containsMouse ? root.cSurface2 : "transparent"

                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 6
                                anchors.rightMargin: 6
                                spacing: 8

                                Rectangle {
                                    width: 15
                                    height: 15
                                    radius: 4
                                    color: modelData.done ? root.cAccent : "transparent"
                                    border.width: 1
                                    border.color: modelData.done ? root.cHi : root.cBorderHi

                                    Text {
                                        anchors.centerIn: parent
                                        visible: modelData.done
                                        text: "✓"
                                        color: root.cBright
                                        font.pixelSize: 10
                                        font.bold: true
                                    }

                                    MouseArea {
                                        anchors.fill: parent
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: root.toggleTask(index)
                                    }
                                }

                                Text {
                                    Layout.fillWidth: true
                                    text: modelData.text
                                    color: modelData.done ? root.cSecondary : root.cText
                                    font.family: "IBM Plex Sans"
                                    font.pixelSize: 12
                                    font.strikeout: modelData.done
                                    elide: Text.ElideRight

                                    MouseArea {
                                        anchors.fill: parent
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: root.toggleTask(index)
                                    }
                                }

                                Rectangle {
                                    width: 18
                                    height: 18
                                    radius: 4
                                    color: delArea.containsMouse ? root.cSurface3 : "transparent"
                                    visible: rowHover.containsMouse || delArea.containsMouse
                                    Text {
                                        anchors.centerIn: parent
                                        text: "×"
                                        color: delArea.containsMouse ? root.cError : root.cSecondary
                                        font.pixelSize: 13
                                    }
                                    MouseArea {
                                        id: delArea
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: root.removeTask(index)
                                    }
                                }
                            }

                            MouseArea {
                                id: rowHover
                                anchors.fill: parent
                                hoverEnabled: true
                                acceptedButtons: Qt.NoButton
                            }
                        }
                    }
                }

                // SCRATCHPAD TAB
                Rectangle {
                    visible: Plasmoid.configuration.activeTab === 1
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    radius: 8
                    color: root.cSurface2
                    border.width: 1
                    border.color: memoArea.activeFocus ? root.cHi : root.cBorder

                    QQC2.ScrollView {
                        anchors.fill: parent
                        anchors.margins: 8

                        QQC2.TextArea {
                            id: memoArea
                            text: Plasmoid.configuration.memoText
                            color: root.cText
                            placeholderText: "Jot down anything..."
                            placeholderTextColor: root.cSecondary
                            font.family: "IBM Plex Sans"
                            font.pixelSize: 12
                            wrapMode: TextEdit.Wrap
                            background: Item {}
                            onTextChanged: {
                                if (text !== Plasmoid.configuration.memoText) {
                                    Plasmoid.configuration.memoText = text
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
