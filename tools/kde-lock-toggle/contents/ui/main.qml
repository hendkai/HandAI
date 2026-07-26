import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.plasma5support as Plasma5Support

PlasmoidItem {
    id: root
    property bool inhibited: false
    implicitWidth: 32
    implicitHeight: 32

    preferredRepresentation: fullRepresentation
    toolTipMainText: inhibited ? "Bildschirmsperre aus" : "Bildschirmsperre an"
    toolTipSubText: inhibited
        ? "Automatische Sperre ist blockiert"
        : "Automatische Sperre ist erlaubt"

    function refresh() {
        statusSource.connectSource(
            "/home/hendrik/HandAI/scripts/screen-lock-inhibit.sh status")
    }

    Plasma5Support.DataSource {
        id: statusSource
        engine: "executable"
        interval: 2000
        connectedSources: [
            "/home/hendrik/HandAI/scripts/screen-lock-inhibit.sh status"
        ]
        onNewData: function(sourceName, data) {
            root.inhibited = String(data.stdout).trim() === "active"
        }
    }

    Plasma5Support.DataSource {
        id: actionSource
        engine: "executable"
        onNewData: function(sourceName, data) {
            disconnectSource(sourceName)
            root.refresh()
        }
    }

    fullRepresentation: PlasmaComponents.ToolButton {
        implicitWidth: 32
        implicitHeight: 32
        Layout.minimumWidth: 32
        Layout.preferredWidth: 32
        icon.name: root.inhibited ? "lock-open" : "system-lock-screen"
        checked: root.inhibited
        checkable: true
        onClicked: actionSource.connectSource(
            "/home/hendrik/HandAI/scripts/screen-lock-inhibit.sh toggle")
    }
}
