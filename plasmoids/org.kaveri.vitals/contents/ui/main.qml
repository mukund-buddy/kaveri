import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.ksysguard.sensors as Sensors

PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    implicitWidth: 350
    implicitHeight: 236

    readonly property color cSurface: "#E0181D1A"
    readonly property color cSurface2: "#252a27"
    readonly property color cSurface3: "#2c322e"
    readonly property color cBorder: "#363c38"
    readonly property color cText: "#c5cdc8"
    readonly property color cSecondary: "#939a96"
    readonly property color cBright: "#e1e6e3"
    readonly property color cAccent: "#56957d"
    readonly property color cHi: "#90bdaa"
    readonly property color cOk: "#739f7c"
    readonly property color cWarn: "#c79d59"
    readonly property color cError: "#b25f56"

    property int cpuTempC: 0
    property int batPct: -1
    property string batStatus: "AC"
    property real diskAvailGb: 0
    property real diskTotalGb: 0
    property string uptimeLabel: "up --"
    property string platformLabel: "KDE Plasma · Kaveri"

    Sensors.Sensor { id: cpuSensor; sensorId: "cpu/all/usage"; updateRateLimit: 1800 }
    Sensors.Sensor { id: ramFreeSensor; sensorId: "memory/physical/free"; updateRateLimit: 2500 }
    Sensors.Sensor { id: ramTotalSensor; sensorId: "memory/physical/total"; updateRateLimit: 15000 }

    readonly property real cpuPct: Math.max(0, Math.min(100, Number(cpuSensor.value) || 0))
    readonly property real ramTotalGib: Math.max(1, (Number(ramTotalSensor.value) || 12309225472) / (1024 * 1024 * 1024))
    readonly property real ramFreeGib: Math.max(0, (Number(ramFreeSensor.value) || 0) / (1024 * 1024 * 1024))
    readonly property real ramUsedGib: Math.max(0, ramTotalGib - ramFreeGib)
    readonly property real ramUsedPct: Math.max(0, Math.min(100, (ramUsedGib / ramTotalGib) * 100))
    readonly property real diskUsedPct: diskTotalGb > 0 ? Math.max(0, Math.min(100, ((diskTotalGb - diskAvailGb) / diskTotalGb) * 100)) : 0

    P5Support.DataSource {
        id: sysInfoSource
        engine: "executable"
        connectedSources: [
            "sh -c 't=0; for z in /sys/class/thermal/thermal_zone*; do ty=$(cat \"$z/type\" 2>/dev/null); case \"$ty\" in x86_pkg_temp|k10temp|TCPU|Package*) t=$(cat \"$z/temp\" 2>/dev/null); break;; esac; done; [ \"$t\" = \"0\" ] && t=$(cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null || echo 0); b=-1; s=AC; for p in /sys/class/power_supply/BAT*; do [ -r \"$p/capacity\" ] && { b=$(cat \"$p/capacity\"); s=$(cat \"$p/status\" 2>/dev/null || echo AC); break; }; done; d=$(df -BG --output=avail,size / | tail -n 1 | tr -dc \"0-9 \"); u=$(cut -d. -f1 /proc/uptime); arch=$(nproc 2>/dev/null || echo 4)T; sess=${XDG_SESSION_TYPE:-wayland}; echo \"$t|$b|$s|$d|$u|$arch · $sess\"'"
        ]
        interval: 8000
        onNewData: (src, data) => {
            const raw = (data["stdout"] || "").trim()
            const parts = raw.split("|")
            if (parts.length >= 6) {
                const t = parseInt(parts[0], 10)
                if (!isNaN(t) && t > 1000) root.cpuTempC = Math.round(t / 1000)
                const b = parseInt(parts[1], 10)
                root.batPct = !isNaN(b) ? Math.max(-1, Math.min(100, b)) : -1
                root.batStatus = parts[2].trim()
                const dParts = parts[3].trim().split(/\s+/)
                if (dParts.length >= 2) {
                    const av = parseFloat(dParts[0])
                    const tot = parseFloat(dParts[1])
                    if (!isNaN(av)) root.diskAvailGb = av
                    if (!isNaN(tot) && tot > 0) root.diskTotalGb = tot
                }
                const upSec = parseInt(parts[4], 10)
                if (!isNaN(upSec)) {
                    const hrs = Math.floor(upSec / 3600)
                    const mins = Math.floor((upSec % 3600) / 60)
                    root.uptimeLabel = hrs > 0 ? ("up " + hrs + "h " + mins + "m") : ("up " + mins + "m")
                }
                if (parts[5].trim()) {
                    root.platformLabel = parts[5].trim() + " · Kaveri 2.0"
                }
            }
        }
    }

    P5Support.DataSource {
        id: launcher
        engine: "executable"
        onNewData: (src, data) => disconnectSource(src)
    }

    function tempColor() {
        if (cpuTempC >= 80) return cError
        if (cpuTempC >= 68) return cWarn
        return cOk
    }

    component VitalsRow: ColumnLayout {
        property string label: ""
        property string valueText: ""
        property real fraction: 0
        property color barColor: root.cHi
        Layout.fillWidth: true
        spacing: 4

        RowLayout {
            Layout.fillWidth: true
            Text {
                text: label
                color: root.cSecondary
                font.family: "IBM Plex Mono"
                font.pixelSize: 10
                font.letterSpacing: 0.7
            }
            Item { Layout.fillWidth: true }
            Text {
                text: valueText
                color: root.cBright
                font.family: "IBM Plex Mono"
                font.pixelSize: 11
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 5
            radius: 2.5
            color: root.cSurface3

            Rectangle {
                width: Math.max(4, parent.width * Math.max(0, Math.min(1, fraction)))
                height: parent.height
                radius: 2.5
                color: barColor
                Behavior on width { NumberAnimation { duration: 250 } }
            }
        }
    }

    fullRepresentation: Item {
        implicitWidth: 350
        implicitHeight: 236
        Layout.minimumWidth: 320
        Layout.minimumHeight: 236
        Layout.preferredWidth: 350
        Layout.preferredHeight: 236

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
                anchors.margins: 20
                spacing: 11

                // Header
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    Text {
                        text: "SYSTEM VITALS"
                        color: root.cText
                        font.family: "IBM Plex Mono"
                        font.pixelSize: 11
                        font.weight: Font.Medium
                        font.letterSpacing: 1.0
                    }

                    Item { Layout.fillWidth: true }

                    Rectangle {
                        radius: 6
                        color: root.cSurface2
                        border.width: 1
                        border.color: root.cBorder
                        implicitWidth: upTxt.implicitWidth + 12
                        implicitHeight: 20
                        Text {
                            id: upTxt
                            anchors.centerIn: parent
                            text: root.uptimeLabel
                            color: root.cSecondary
                            font.family: "IBM Plex Mono"
                            font.pixelSize: 10
                        }
                    }

                    Rectangle {
                        radius: 6
                        color: root.cSurface2
                        border.width: 1
                        border.color: root.cBorder
                        implicitWidth: 22
                        implicitHeight: 20
                        Text {
                            anchors.centerIn: parent
                            text: "↗"
                            color: root.cHi
                            font.family: "IBM Plex Sans"
                            font.pixelSize: 11
                        }
                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: launcher.connectSource("plasma-systemmonitor >/dev/null 2>&1 &")
                        }
                    }
                }

                VitalsRow {
                    label: "CPU · " + (root.cpuTempC > 0 ? root.cpuTempC + "°C" : "--°C")
                    valueText: Math.round(root.cpuPct) + "%"
                    fraction: root.cpuPct / 100
                    barColor: root.cpuTempC >= 80 ? root.cError : (root.cpuPct > 85 ? root.cWarn : root.cHi)
                }

                VitalsRow {
                    label: "MEMORY"
                    valueText: root.ramUsedGib.toFixed(1) + " / " + root.ramTotalGib.toFixed(1) + " GB"
                    fraction: root.ramUsedPct / 100
                    barColor: root.ramUsedPct > 82 ? root.cWarn : root.cAccent
                }

                VitalsRow {
                    label: "STORAGE /"
                    valueText: Math.round(root.diskAvailGb) + " GB free"
                    fraction: root.diskUsedPct / 100
                    barColor: root.diskUsedPct > 85 ? root.cError : root.cOk
                }

                VitalsRow {
                    label: "BATTERY"
                    valueText: root.batPct >= 0
                               ? (root.batPct + "% · " + (root.batStatus === "Charging" ? "AC+" : (root.batStatus === "Full" ? "Full" : "Batt")))
                               : "AC Power"
                    fraction: root.batPct >= 0 ? (root.batPct / 100) : 1.0
                    barColor: root.batPct >= 0 && root.batPct <= 20 && root.batStatus !== "Charging" ? root.cError : root.cHi
                }

                // Footer pill
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    Rectangle {
                        width: 6
                        height: 6
                        radius: 3
                        color: root.tempColor()
                    }
                    Text {
                        text: root.platformLabel
                        color: root.cSecondary
                        font.family: "IBM Plex Mono"
                        font.pixelSize: 10
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                    }
                }
            }
        }
    }
}
