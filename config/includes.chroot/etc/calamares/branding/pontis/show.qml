/* Pendant la copie : le pont, et une phrase. */
import QtQuick 2.0
import calamares.slideshow 1.0

Presentation {
    id: presentation
    readonly property var textes: ({
        fr: ["Pontis OS s'installe", "Cela prend quelques minutes. Laissez l'ordinateur allumé."],
        de: ["Pontis OS wird installiert", "Das dauert einige Minuten. Lassen Sie den Computer eingeschaltet."],
        it: ["Installazione di Pontis OS", "Richiede qualche minuto. Lasciate acceso il computer."],
        en: ["Installing Pontis OS", "This takes a few minutes. Keep the computer switched on."] })
    readonly property var t: textes[Qt.locale().name.substr(0, 2)] || textes.en

    Slide {
        Column {
            anchors.centerIn: parent
            spacing: 14
            Image { source: "diapo.png"; width: 448; height: 252; smooth: true; anchors.horizontalCenter: parent.horizontalCenter }
            Text { text: presentation.t[0]; font.pixelSize: 24; font.bold: true; color: "#000000"; anchors.horizontalCenter: parent.horizontalCenter }
            Text { text: presentation.t[1]; font.pixelSize: 14; color: "#1D1D1E"; anchors.horizontalCenter: parent.horizontalCenter }
        }
    }
}
