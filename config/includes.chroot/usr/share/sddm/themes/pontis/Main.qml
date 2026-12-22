/* Page de connexion Pontis (SDDM). GPL-3.0. */
import QtQuick

Rectangle {
    id: page
    width: 1280
    height: 800
    color: "black"

    readonly property color accent: "#2ec4b6"
    readonly property real e: Math.min(width / 1280, height / 800)
    readonly property string langue: Qt.locale().name.substring(0, 2)
    readonly property var textes: ({
        fr: ["Mot de passe", "Ouvrir la session", "Mot de passe incorrect", "Majuscules verrouillées", "Redémarrer", "Éteindre"],
        de: ["Passwort", "Anmelden", "Falsches Passwort", "Feststelltaste aktiv", "Neu starten", "Ausschalten"],
        it: ["Password", "Accedi", "Password errata", "Blocco maiuscole attivo", "Riavvia", "Spegni"],
        es: ["Contraseña", "Iniciar sesión", "Contraseña incorrecta", "Bloq Mayús activado", "Reiniciar", "Apagar"],
        en: ["Password", "Log in", "Wrong password", "Caps Lock is on", "Restart", "Shut down"]
    })
    readonly property var t: textes[langue] || textes.en

    property int rang: Math.max(0, userModel.lastIndex)
    property var comptes: []          // [identifiant, nom affiché]
    property int seance: Math.max(0, sessionModel.lastIndex)
    property string erreur: ""
    readonly property var compte: comptes[Math.min(rang, comptes.length - 1)] || ["", ""]

    Instantiator {
        model: userModel
        delegate: QtObject { Component.onCompleted: {
            var liste = page.comptes.slice()
            liste[index] = [model.name, model.realName || model.name]
            page.comptes = liste
        } }
    }
    Instantiator {
        model: sessionModel
        delegate: QtObject { Component.onCompleted: if (String(model.file).indexOf("labwc") >= 0) page.seance = index }
    }

    function entrer() {
        erreur = ""
        sddm.login(compte[0], mdp.text, seance)
    }
    Connections {
        target: sddm
        function onLoginFailed() { page.erreur = page.t[2]; mdp.text = ""; mdp.forceActiveFocus() }
    }

    Image {
        anchors.fill: parent
        source: config.background
        fillMode: Image.PreserveAspectCrop
    }
    Rectangle { anchors.fill: parent; color: "black"; opacity: 0.28 }

    Item {                              // la carte, dessinée en 1280x800 puis mise à l'échelle
        width: 1280
        height: 800
        anchors.centerIn: parent
        scale: page.e

        Rectangle {
            x: 440; y: 190; width: 400; height: 430; radius: 30; color: "white"

            Rectangle {
                x: 140; y: 40; width: 120; height: 120; radius: 60; color: page.accent
                Text {
                    anchors.centerIn: parent
                    text: page.compte[1].charAt(0).toUpperCase()
                    color: "white"; font.pixelSize: 56; font.bold: true
                }
                MouseArea {              // plusieurs comptes : toucher le rond passe au suivant
                    anchors.fill: parent
                    enabled: page.comptes.length > 1
                    cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                    onClicked: { page.rang = (page.rang + 1) % page.comptes.length; mdp.text = ""; page.erreur = "" }
                }
            }
            Text {
                x: 20; y: 180; width: 360; height: 40
                horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                text: page.compte[1]; elide: Text.ElideRight
                color: "black"; font.pixelSize: 30; font.bold: true
            }
            Rectangle {
                x: 50; y: 250; width: 300; height: 54; radius: 27; color: "#eeeeee"
                TextInput {
                    id: mdp
                    anchors.fill: parent; anchors.leftMargin: 28; anchors.rightMargin: 28
                    verticalAlignment: TextInput.AlignVCenter
                    echoMode: TextInput.Password
                    color: "black"; font.pixelSize: 18; clip: true; focus: true
                    onAccepted: page.entrer()
                    onTextEdited: page.erreur = ""
                }
                Text {
                    x: 28; anchors.verticalCenter: parent.verticalCenter
                    visible: mdp.text === ""
                    text: page.t[0]; color: "#828282"; font.pixelSize: 18
                }
            }
            Rectangle {
                x: 50; y: 330; width: 300; height: 54; radius: 27; color: page.accent
                Text { anchors.centerIn: parent; text: page.t[1]; color: "black"; font.pixelSize: 18; font.bold: true }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: page.entrer() }
            }
            Text {
                x: 20; y: 394; width: 360
                horizontalAlignment: Text.AlignHCenter
                text: page.erreur !== "" ? page.erreur : (keyboard.capsLock ? page.t[3] : "")
                color: "#c0392b"; font.pixelSize: 15
            }
        }
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 744; spacing: 44
            Repeater {
                model: [[page.t[4], function() { sddm.reboot() }], [page.t[5], function() { sddm.powerOff() }]]
                Text {
                    text: modelData[0]; color: "white"; font.pixelSize: 16
                    MouseArea { anchors.fill: parent; anchors.margins: -12; cursorShape: Qt.PointingHandCursor; onClicked: modelData[1]() }
                }
            }
        }
    }

    /* l'ouverture, par-dessus : la suite de l'écran de chargement */
    Rectangle {
        id: ouverture
        anchors.fill: parent
        color: "transparent"
        readonly property int nombre: 78
        property real avance: 0
        property int pretes: 0
        readonly property int vue: Math.floor(avance)
        visible: avance < nombre

        Rectangle { anchors.fill: parent; color: "black"; visible: ouverture.pretes < ouverture.nombre }
        Repeater {
            model: ouverture.nombre
            Image {
                anchors.fill: parent
                source: "ouverture/o" + index + ".png"
                fillMode: Image.PreserveAspectCrop
                asynchronous: index > 0
                visible: index === ouverture.vue
                property bool comptee: false
                function compter() { if (!comptee && (status === Image.Ready || status === Image.Error)) { comptee = true; ouverture.pretes++ } }
                onStatusChanged: compter()
                Component.onCompleted: compter()
            }
        }
        NumberAnimation on avance {
            running: ouverture.pretes >= ouverture.nombre
            from: 0; to: ouverture.nombre; duration: 2600
        }
    }
}
