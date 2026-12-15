var haut = new Panel;
haut.location = "top";
haut.height = 32;
haut.floating = false;
haut.addWidget("org.kde.plasma.kickoff");
haut.addWidget("org.kde.plasma.panelspacer");
haut.addWidget("org.kde.plasma.digitalclock");
haut.addWidget("org.kde.plasma.panelspacer");
haut.addWidget("org.kde.plasma.systemtray");

var quai = new Panel;
quai.location = "bottom";
quai.height = 54;
quai.lengthMode = "fit";
quai.alignment = "center";
quai.floating = true;
quai.hiding = "dodgewindows";
var taches = quai.addWidget("org.kde.plasma.icontasks");
taches.currentConfigGroup = ["General"];
taches.writeConfig("launchers", ["applications:org.kde.dolphin.desktop",
    "applications:pontis-hub.desktop", "applications:org.kde.discover.desktop", "applications:pontis-android.desktop",
    "applications:org.kde.konsole.desktop", "applications:systemsettings.desktop"]);

var bureaux = desktops();
for (var i = 0; i < bureaux.length; i++) {
    bureaux[i].wallpaperPlugin = "org.kde.image";
    bureaux[i].currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    bureaux[i].writeConfig("Image", "file:///usr/share/wallpapers/Pontis/");
}
