import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.plasma5support as Plasma5Support

PlasmoidItem {
    id: root
    implicitWidth: 245
    implicitHeight: 32
    property int percent: 0
    property string phase: "Warte auf Build"
    property double finishEpoch: 0
    property int nowEpoch: Math.floor(Date.now() / 1000)
    property string statusFile: "/tmp/handai-build-progress.json"
    property int remainingSeconds: Math.max(0, Math.floor(finishEpoch - nowEpoch))
    property string etaText: {
        if (percent >= 100)
            return "fertig"
        if (finishEpoch <= 0)
            return "ETA --:--"
        const hours = Math.floor(remainingSeconds / 3600)
        const minutes = Math.floor((remainingSeconds % 3600) / 60)
        const seconds = remainingSeconds % 60
        const pad = value => String(value).padStart(2, "0")
        return hours > 0
            ? "ETA " + hours + ":" + pad(minutes) + ":" + pad(seconds)
            : "ETA " + pad(minutes) + ":" + pad(seconds)
    }

    preferredRepresentation: fullRepresentation
    toolTipMainText: "HandAI Image Build"
    toolTipSubText: phase + " — " + percent + "% — " + etaText

    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: root.nowEpoch = Math.floor(Date.now() / 1000)
    }

    Plasma5Support.DataSource {
        engine: "executable"
        connectedSources: ["/home/hendrik/HandAI/scripts/read-build-progress.sh"]
        interval: 2000

        onNewData: function(sourceName, data) {
            try {
                const value = JSON.parse(data.stdout)
                root.percent = Math.max(0, Math.min(100, Number(value.percent)))
                root.phase = String(value.phase)
                root.finishEpoch = Number(value.finishEpoch || 0)
            } catch (error) {
                root.phase = "Buildstatus nicht verfügbar"
            }
        }
    }

    fullRepresentation: RowLayout {
        implicitWidth: 245
        implicitHeight: 32
        Layout.minimumWidth: 245
        Layout.preferredWidth: 245
        spacing: 5

        PlasmaComponents.ProgressBar {
            Layout.preferredWidth: 92
            from: 0
            to: 100
            value: root.percent
        }

        PlasmaComponents.Label {
            text: root.percent + "%"
        }

        PlasmaComponents.Label {
            Layout.minimumWidth: 78
            text: root.etaText
            font.features: { "tnum": 1 }
        }
    }
}
