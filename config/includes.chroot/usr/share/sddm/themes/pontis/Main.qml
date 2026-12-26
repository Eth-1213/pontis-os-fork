/* Page de connexion Pontis (SDDM) : l'heure, le compte et le mot de passe posés sur le pont. GPL-3.0. */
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
        fr: ["Mot de passe", "Mot de passe incorrect", "Majuscules verrouillées", "Redémarrer", "Éteindre"],
        de: ["Passwort", "Falsches Passwort", "Feststelltaste aktiv", "Neu starten", "Ausschalten"],
        it: ["Password", "Password errata", "Blocco maiuscole attivo", "Riavvia", "Spegni"],
        es: ["Contraseña", "Contraseña incorrecta", "Bloq Mayús activado", "Reiniciar", "Apagar"],
        en: ["Password", "Wrong password", "Caps Lock is on", "Restart", "Shut down"]
    })
    readonly property var t: textes[langue] || textes.en

    property int rang: Math.max(0, userModel.lastIndex)
    property var comptes: []          // [identifiant, nom affiché]
    property int seance: Math.max(0, sessionModel.lastIndex)
    property string erreur: ""
    readonly property var compte: comptes[Math.min(rang, comptes.length - 1)] || ["", ""]

    /* le fond suit le choix fait dans les Réglages (theme.conf.user, écrit par lib/pontis/fonds.py).
       Seuls les ponts livrés sont acceptés : tout autre nom ramène Londres */
    readonly property var ponts: ["londres", "ada", "brooklyn", "calatrava", "chaban-delmas", "erasmus", "george-washington", "golden-gate", "indian-river", "köhlbrand", "molenbrug", "rafael-urdaneta", "rama-viii", "rion-antirion", "russky", "severin", "świętokrzyski", "vasco-da-gama", "yavuz-sultan-selim", "zolotoy-rog"]
    readonly property string pont: ponts.indexOf(String(config.pont)) >= 0 ? String(config.pont) : "londres"
    readonly property string image: pont + (String(config.nuit) === "true" ? "-nuit" : "")
    readonly property bool origine: image === "londres"
    readonly property url imageFond: Qt.resolvedUrl(origine ? "fond.png" : "ponts/" + image + "-fond.jpg")
    readonly property url imageDevant: Qt.resolvedUrl(origine ? "devant.png" : "ponts/" + image + "-devant.png")
    readonly property url imageFlou: Qt.resolvedUrl(origine ? "flou.png" : "ponts/" + image + "-flou.jpg")

    /* verre dépoli : la même photo, floutée à l'avance, découpée à la forme voulue
       (sans module d'effets ni carte graphique). gauche, haut : place dans le dessin 1280x800 */
    component Verre: Canvas {
        property real gauche: 0
        property real haut: 0
        property real rayon: 24
        readonly property url flou: page.imageFlou
        readonly property string cadre: page.width + "x" + page.height + " " + fond.implicitHeight
        onCadreChanged: requestPaint()
        onImageLoaded: requestPaint()
        Component.onCompleted: loadImage(flou)
        onPaint: {
            var c = getContext("2d")
            c.clearRect(0, 0, width, height)
            if (!isImageLoaded(flou) || fond.implicitWidth <= 0) return
            var l = 1920 * page.k, h = fond.implicitHeight * page.k
            var x = page.width / 2 + (gauche - 640) * page.e, y = page.height / 2 + (haut - 400) * page.e
            c.save()
            c.beginPath()
            c.roundedRect(0, 0, width, height, rayon, rayon)
            c.clip()
            c.drawImage(flou, ((page.width - l) / 2 - x) / page.e, -y / page.e, l / page.e, h / page.e)
            c.fillStyle = Qt.rgba(1, 1, 1, 0.18)
            c.fillRect(0, 0, width, height)
            c.restore()
        }
    }

    /* le fin trait de verre, comme sur le bureau (verre.py) : la lumière entre en haut à gauche, ressort en bas à droite */
    component Reflet: Canvas {
        property real rayon: height / 2
        anchors.fill: parent
        onPaint: {
            var c = getContext("2d")
            c.clearRect(0, 0, width, height)
            var a = 1 / width, b = 1 / height, t = 2 / (a * a + b * b)
            var g = c.createLinearGradient(0, 0, a * t, b * t)
            var teintes = [[0, .67], [.375, .41], [.75, .05], [1.4, .05], [1.7, .23], [2, .39]]
            for (var i = 0; i < teintes.length; i++)
                g.addColorStop(teintes[i][0] / 2, Qt.rgba(1, 1, 1, teintes[i][1]))
            c.strokeStyle = g
            c.lineWidth = 1.2
            c.beginPath()
            c.roundedRect(.65, .65, width - 1.3, height - 1.3, rayon - .65, rayon - .65)
            c.stroke()
        }
    }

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

    property date maintenant: new Date()
    Timer { interval: 1000; running: true; repeat: true; onTriggered: page.maintenant = new Date() }

    /* SDDM quitte cet écran dès que le mot de passe est bon : on enregistre l'image de la page avant,
       et la session la fait éclater en grains (usr/local/bin/pontis-deverrouillage). La connexion ne
       doit jamais dépendre de cette image : sans réponse au bout de 2 s, on ouvre quand même */
    property var demande: null           // connexion préparée, pas encore envoyée
    property bool occupe: false          // envoyée ou sur le point de l'être : on n'en lance pas deux
    function ouvrir() {
        if (!demande) return
        var d = demande
        demande = null
        secours.stop()
        reponse.restart()
        sddm.login(d.nom, d.mot, d.seance)
    }
    Timer { id: secours; interval: 2000; onTriggered: page.ouvrir() }
    Timer { id: reponse; interval: 15000; onTriggered: { page.occupe = false; mdp.text = "" } }

    function entrer() {
        if (occupe) return
        occupe = true
        erreur = ""
        demande = { nom: compte[0], mot: mdp.text, seance: seance }
        /* dans l'image enregistrée, toujours huit points : la longueur du mot de passe n'y paraît pas */
        mdp.text = "00000000"
        secours.restart()
        if (!contenu.grabToImage(function(image) { image.saveToFile("/tmp/pontis-connexion.png"); page.ouvrir() }))
            ouvrir()
    }
    Connections {
        target: sddm
        function onLoginFailed() { reponse.stop(); page.occupe = false; page.erreur = page.t[1]; mdp.text = ""; mdp.forceActiveFocus() }
    }

    /* l'effet de profondeur : l'heure est posée dans le ciel, le pont passe devant. Les deux suivent la
       photo (et non l'écran), pour que les tours cachent toujours les chiffres au même endroit */
    readonly property real k: Math.max(width / 1920, height / 1280)

    Item {
        id: contenu
        anchors.fill: parent

        Image {
            id: fond
            anchors.fill: parent
            source: page.imageFond
            fillMode: Image.PreserveAspectCrop
            verticalAlignment: Image.AlignTop          // l'horloge et le pont de devant se calent sur le haut
        }
        Rectangle { anchors.fill: parent; color: "black"; opacity: 0.30 }

        Canvas {                     // date et heure sont le verre : la photo floutée, découpée à la forme des lettres
            id: horloge
            readonly property real s: Math.min(page.k * 1.5, page.width / 700)   // 1 en 1280x800 ; bornée en écran étroit
            x: page.width / 2 - 350 * s; y: 0
            width: 700 * s; height: 240 * s
            readonly property url flou: page.imageFlou
            readonly property string heure: Qt.formatTime(page.maintenant, "HH:mm")
            readonly property string jour: page.maintenant.toLocaleDateString(Qt.locale(), page.langue === "en" ? "dddd, MMMM d" : "dddd d MMMM")
            readonly property string cadre: width + " " + fond.implicitHeight + " " + jour + heure
            onCadreChanged: requestPaint()
            onImageLoaded: requestPaint()
            Component.onCompleted: loadImage(flou)
            onPaint: {
                var c = getContext("2d")
                c.reset()
                if (!isImageLoaded(flou)) return
                var police = "px \"" + (Qt.fontFamilies().indexOf("Inter") >= 0 ? "Inter" : "DejaVu Sans") + "\""   // un nom réel, sinon l'heure sort minuscule
                c.textAlign = "center"
                c.fillStyle = "white"
                c.font = "bold " + Math.round(28 * s) + police
                c.fillText(jour, width / 2, 56 * s)
                c.font = "bold " + Math.round(188 * s) + police
                c.fillText(heure, width / 2, 214 * s)
                c.globalCompositeOperation = "source-in"
                c.drawImage(flou, (page.width - 1920 * page.k) / 2 - x, 0, 1920 * page.k, fond.implicitHeight * page.k)
                c.globalCompositeOperation = "source-atop"
                c.fillStyle = Qt.rgba(1, 1, 1, 0.66)
                c.fillRect(0, 0, width, height)
            }
        }
        Image {                      // le pont sans son ciel (artwork/demarrage/ouverture.py)
            source: page.imageDevant
            width: 1920 * page.k; height: 515 * page.k
            x: (page.width - width) / 2; y: 0
        }

        Item {                              // sans fenêtre : dessiné en 1280x800 puis mis à l'échelle
            width: 1280
            height: 800
            anchors.centerIn: parent
            scale: page.e

            Rectangle {
                x: 596; y: 496; width: 88; height: 88; radius: 44; color: page.accent
                Text {
                    anchors.centerIn: parent
                    text: page.compte[1].charAt(0).toUpperCase()
                    color: "white"; font.pixelSize: 40; font.bold: true
                }
                Reflet {}
                MouseArea {                  // plusieurs comptes : toucher le rond passe au suivant
                    anchors.fill: parent
                    enabled: page.comptes.length > 1
                    cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                    onClicked: { page.rang = (page.rang + 1) % page.comptes.length; mdp.text = ""; page.erreur = "" }
                }
            }
            Text {
                x: 340; y: 594; width: 600; height: 36
                horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                text: page.compte[1]; elide: Text.ElideRight
                color: "white"; font.pixelSize: 26; font.weight: Font.DemiBold
            }
            Item {
                x: 500; y: 646; width: 280; height: 48

                Verre { anchors.fill: parent; gauche: 500; haut: 646; rayon: height / 2 }
                Reflet {}
                TextMetrics { id: majuscule; font.pixelSize: 17; text: "M" }
                TextInput {
                    id: mdp
                    x: 24; width: parent.width - 74
                    y: Math.round(parent.height / 2 - baselineOffset - majuscule.tightBoundingRect.y - majuscule.tightBoundingRect.height / 2)
                    cursorDelegate: Rectangle { width: 1; color: "white"; visible: mdp.text !== "" && !page.occupe }
                    echoMode: TextInput.Password
                    color: "white"; font.pixelSize: 17; clip: true; focus: true
                    onAccepted: page.entrer()
                    readOnly: page.occupe
                    onTextEdited: page.erreur = ""
                }
                Text {
                    x: 24
                    y: Math.round(parent.height / 2 - baselineOffset - majuscule.tightBoundingRect.y - majuscule.tightBoundingRect.height / 2)
                    visible: mdp.text === ""
                    text: page.t[0]; color: "#ebebeb"; font.pixelSize: 17
                }
                Rectangle {                  // le chevron, dessiné : pas de symbole de police
                    x: 238; y: 6; width: 36; height: 36; radius: 18; color: "white"
                    Rectangle { x: 12.1; y: 13; width: 13.3; height: 3; radius: 1.5; color: "black"; rotation: 43; antialiasing: true }
                    Rectangle { x: 12.1; y: 20; width: 13.3; height: 3; radius: 1.5; color: "black"; rotation: -43; antialiasing: true }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: page.entrer() }
                }
            }
            Text {
                x: 340; y: 704; width: 600
                horizontalAlignment: Text.AlignHCenter
                text: page.erreur !== "" ? page.erreur : (keyboard && keyboard.capsLock ? page.t[2] : "")
                color: "white"; font.pixelSize: 15; font.weight: Font.DemiBold
            }
            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                y: 752; spacing: 44
                Repeater {
                    model: [[page.t[3], function() { sddm.reboot() }], [page.t[4], function() { sddm.powerOff() }]]
                    Text {
                        text: modelData[0]; color: "white"; font.pixelSize: 16
                        MouseArea { anchors.fill: parent; anchors.margins: -12; cursorShape: Qt.PointingHandCursor; onClicked: modelData[1]() }
                    }
                }
            }
        }
    }

    /* l'ouverture, par-dessus : la suite de l'écran de chargement */
    Rectangle {
        id: ouverture
        anchors.fill: parent
        color: "transparent"
        readonly property int nombre: 30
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
            from: 0; to: ouverture.nombre; duration: 1000
        }
    }
}
