"""Build the Apps and QuickSearch prototype without modifying the V7 archive."""
from pathlib import Path

root = Path(__file__).resolve().parent
html = (root.parent / "Pulsar-v7.html").read_text()
button = """'<button class="qs-trigger" onclick="openSearch()" aria-haspopup="dialog">'+ic('search',18)+' QuickSearch</button>'+"""
# Keep V7 page IDs stable for app icons, window positions and launch animations.
patches = {
    "ic('wifi')+ic('volume-2')": button + "ic('wifi')+ic('volume-2')",
    "'Applications','Lanceur'": "'Apps',null",
    "dockItems=[3,2,1,": "dockItems=[3,1,",
    "'blocks','grid-2x2'": "'grid-2x2','grid-2x2'",
    'onclick="show(2)"': 'onclick="openApps()"',
    'onclick="show(1)"': 'onclick="openApps()"',
    "function show(page,source){": "function show(page,source){\n if(page===1)return openApps()",
    "e.preventDefault();show(2)": "e.preventDefault();openSearch()",
}
for marker, replacement in patches.items():
    assert html.count(marker) == 1, marker
    html = html.replace(marker, replacement)
(root.parent / 'QuickSearch.html').write_text(html + (root / 'quicksearch.inc').read_text())
