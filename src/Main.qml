import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

ApplicationWindow {
    id: window
    width: 690
    height: 360
    minimumWidth: 590
    minimumHeight: 320
    visible: true
    title: "OBSBOT Linx Buddy"
    color: theme.background
    Material.theme: theme.light ? Material.Light : Material.Dark
    Material.accent: theme.accent
    Material.background: theme.background
    Material.foreground: theme.foreground

    Shortcut { sequence: "Ctrl+R"; onActivated: backend.refresh() }
    Shortcut { sequence: "Ctrl+Q"; onActivated: Qt.quit() }
    Component.onCompleted: backend.refresh()

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 14
        LayoutMirroring.enabled: Qt.application.layoutDirection === Qt.RightToLeft
        LayoutMirroring.childrenInherit: true

        RowLayout {
            Layout.fillWidth: true
            ColumnLayout {
                Layout.fillWidth: true
                Label { text: "OBSBOT Tiny SE"; font.pixelSize: 25; font.bold: true }
                Label {
                    objectName: "cameraState"
                    text: backend.status.sleeping === true ? qsTr("Sleeping")
                          : backend.status.sleeping === false ? qsTr("Awake") : qsTr("Camera unavailable")
                    color: backend.status.sleeping === false ? theme.accent : theme.foreground
                }
            }
            Button {
                objectName: "refreshButton"
                text: qsTr("Refresh")
                enabled: !backend.busy
                onClicked: backend.refresh()
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 18
            GroupBox {
                title: qsTr("Power and tracking")
                Layout.fillWidth: true
                Layout.alignment: Qt.AlignTop
                enabled: !backend.busy && typeof backend.status.sleeping === "boolean"
                ColumnLayout {
                    anchors.fill: parent
                    Button {
                        objectName: "powerButton"
                        Layout.fillWidth: true
                        text: backend.status.sleeping === true ? qsTr("Wake camera") : qsTr("Sleep camera")
                        onClicked: backend.setSleeping(backend.status.sleeping === false)
                    }
                    Label { text: qsTr("Tracking speed") }
                    RowLayout {
                        Button {
                            text: qsTr("Standard")
                            checkable: true
                            checked: backend.status.tracking_speed === "standard"
                            enabled: !backend.status.sleeping
                            onClicked: backend.setTrackingSpeed("standard")
                        }
                        Button {
                            text: qsTr("Sport")
                            checkable: true
                            checked: backend.status.tracking_speed === "sport"
                            enabled: !backend.status.sleeping
                            onClicked: backend.setTrackingSpeed("sport")
                        }
                    }
                }
            }

            GroupBox {
                title: qsTr("Image and position")
                Layout.fillWidth: true
                Layout.alignment: Qt.AlignTop
                enabled: !backend.busy && backend.controls.length > 0
                ColumnLayout {
                    id: editor
                    anchors.fill: parent
                    readonly property var selected: control.currentIndex < 0 ? ({}) : backend.controls[control.currentIndex] || ({})
                    readonly property var choices: selected.choices || ({})
                    ComboBox {
                        id: control
                        Layout.fillWidth: true
                        model: backend.controls
                        textRole: "name"
                        displayText: currentIndex < 0 ? qsTr("Select a control") : currentText.replace(/_/g, " ")
                    }
                    RowLayout {
                        SpinBox {
                            id: numeric
                            Layout.fillWidth: true
                            visible: editor.selected.type !== "menu"
                            from: editor.selected.min ?? 0
                            to: editor.selected.max ?? 1
                            stepSize: editor.selected.step ?? 1
                            value: editor.selected.value ?? 0
                            editable: true
                        }
                        ComboBox {
                            id: menuValue
                            Layout.fillWidth: true
                            visible: editor.selected.type === "menu"
                            model: Object.keys(editor.choices)
                            currentIndex: model.indexOf(String(editor.selected.value))
                            delegate: ItemDelegate {
                                required property string modelData
                                text: editor.choices[modelData] ?? modelData
                                width: menuValue.width
                            }
                            displayText: editor.choices[currentText] ?? ""
                        }
                        Button {
                            text: qsTr("Apply")
                            enabled: editor.selected.name !== undefined && !(editor.selected.flags || []).some(
                                         flag => ["inactive", "read-only", "disabled", "grabbed"].includes(flag))
                                     && (!menuValue.visible || menuValue.currentIndex >= 0)
                            onClicked: backend.setControl(editor.selected.name,
                                                          menuValue.visible ? Number(menuValue.currentText) : numeric.value)
                        }
                    }
                }
            }
        }

        Label {
            Layout.fillWidth: true
            visible: backend.busy || backend.error.length > 0
            text: backend.busy ? qsTr("Communicating with camera…") : backend.error
            wrapMode: Text.Wrap
        }
        Item { Layout.fillHeight: true }
    }
}
