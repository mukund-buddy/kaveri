// Kaveri 2.0 Plasma Desktop & Panel Layout
// Top floating status bar + Bottom centered auto-dodging dock + Home Screen Studio Grid

// 1. Replace panels with Top Status Bar + Bottom Floating Dock
var existingPanels = panels();
for (var i = 0; i < existingPanels.length; i++) {
    existingPanels[i].remove();
}

// Top Floating Status Bar (32 px)
var topBar = new Panel("org.kde.panel");
topBar.location = "top";
topBar.height = 32;
topBar.floating = true;
topBar.hiding = "none";
topBar.lengthMode = "fill";

var kickoff = topBar.addWidget("org.kde.plasma.kickoff");
kickoff.currentConfigGroup = ["General"];
kickoff.writeConfig("icon", "start-here-kaveri");
kickoff.writeConfig("favoritesPortedToKAstats", true);
kickoff.writeConfig("showAppsByName", true);
kickoff.currentConfigGroup = ["Shortcuts"];
kickoff.writeConfig("global", "Alt+F1");

var pager = topBar.addWidget("org.kde.plasma.pager");
pager.currentConfigGroup = ["General"];
pager.writeConfig("displayedText", "Number");
pager.writeConfig("wrapPage", true);

topBar.addWidget("org.kde.plasma.panelspacer");

var topClock = topBar.addWidget("org.kde.plasma.digitalclock");
topClock.currentConfigGroup = ["Appearance"];
topClock.writeConfig("showDate", true);
topClock.writeConfig("showSeconds", false);
topClock.writeConfig("fontWeight", 500);
topClock.writeConfig("dateDisplayFormat", "BesideTime");

topBar.addWidget("org.kde.plasma.panelspacer");

var tray = topBar.addWidget("org.kde.plasma.systemtray");
tray.currentConfigGroup = ["General"];
tray.writeConfig("hiddenItems", "org.kde.plasma.clipboard,org.kde.plasma.mediacontroller,org.kde.plasma.manage-inputmethod");

topBar.addWidget("org.kde.plasma.showdesktop");

// Bottom Centered Floating Dock (46 px, auto-dodge windows)
var dock = new Panel("org.kde.panel");
dock.location = "bottom";
dock.height = 46;
dock.floating = true;
dock.alignment = "center";
dock.lengthMode = "fit";
dock.hiding = "dodgewindows";

var tasks = dock.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
    "applications:org.kde.dolphin.desktop",
    "applications:org.kde.konsole.desktop",
    "applications:org.kde.kate.desktop",
    "preferred://browser",
    "applications:systemsettings.desktop",
    "applications:org.kubuntu.manage-software.desktop"
]);
tasks.writeConfig("onlyGroupWhenFull", true);

dock.addWidget("org.kde.plasma.trash");

// 2. Home Screen Studio Dashboard on primary desktop
var ds = desktops();
if (ds.length > 0) {
    var desk = ds[0];

    // Remove previous Kaveri widgets and stale geometry entries so re-running stays clean
    var curWidgets = desk.widgets();
    var hasNonKaveri = false;
    for (var w = 0; w < curWidgets.length; w++) {
        if (curWidgets[w].type.indexOf("org.kaveri.") === 0) {
            curWidgets[w].remove();
        } else {
            hasNonKaveri = true;
        }
    }
    if (!hasNonKaveri) {
        desk.currentConfigGroup = [];
        desk.writeConfig("ItemGeometries-1366x768", "");
        desk.writeConfig("ItemGeometries-1920x1080", "");
        desk.writeConfig("ItemGeometriesHorizontal", "");
        desk.writeConfig("ItemGeometriesVertical", "");
    }

    var geo = screenGeometry(desk.screen);
    var x1 = geo && geo.width >= 1600 ? Math.round(geo.width * 0.055) : 48;
    var y1 = geo && geo.height >= 900 ? Math.round(geo.height * 0.12) : 88;
    var x2 = x1 + 440;
    var y2 = y1 + 256;

    // Left column (w=420): Dawn Clock + Workspace Hub
    desk.addWidget("org.kaveri.clock", x1, y1, 420, 236);
    desk.addWidget("org.kaveri.hub",   x1, y2, 420, 204);

    // Right column (w=350): System Vitals + Desk Notes
    // Leaves right side clear for the Dawn Moon & River Gorge
    desk.addWidget("org.kaveri.vitals", x2, y1, 350, 236);
    desk.addWidget("org.kaveri.notes",  x2, y2, 350, 204);
}
