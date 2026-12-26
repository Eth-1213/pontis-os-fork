// Fabrique toutes les icônes Pontis : chaque dessin en clair et en sombre, dans chaque couleur.
// Usage (depuis ce dossier, avec Playwright) : node generer.js
// Les couleurs doivent rester les mêmes que dans usr/local/lib/pontis/couleurs.py.
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const { corbeille, IMAGES } = require('./corbeille');
const SORTIE = path.join(__dirname, '../../config/includes.chroot/usr/share/icons/Pontis/variantes');
const TAILLE = 192;
// teinte, saturation, facteur de luminosité (null : couleurs d'origine)
const COULEURS = { turquoise: null, bleu: [214, .95, 1.06], violet: [268, .75, 1.12], rose: [328, .85, 1.12], rouge: [356, .85, 1.08],
  orange: [25, .95, 1.02], jaune: [44, .95, .98], vert: [140, .62, .98], graphite: [220, .04, 1.05] };

function teinte(hex, couleur) {
  const c = COULEURS[couleur]; if (!c) return hex;
  const v = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255);
  const l = Math.min(.93, (Math.max(...v) + Math.min(...v)) / 2 * c[2]), a = c[1] * Math.min(l, 1 - l);
  const f = n => { const k = (n + c[0] / 30) % 12; return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))).toString(16).padStart(2, '0'); };
  return '#' + f(0) + f(8) + f(4);
}

function habiller(t, sombre, couleur) {
  if (sombre) {
    t = t.replace(/stop-color="#ffffff"([^>]*)\/><stop offset="1" stop-color="#dfe6e8"/, 'stop-color="#3b3b3d"$1/><stop offset="1" stop-color="#171718"')
      .replace(/stroke="#(128b82|0c6f68)"/g, 'stroke="#2fc9ba"')
      .replace(/stop-color="#ffffff" stop-opacity="0\.95"\/><stop offset="1" stop-color="#ffffff" stop-opacity="0\.45"/g, 'stop-color="#ffffff" stop-opacity="0.5"/><stop offset="1" stop-color="#ffffff" stop-opacity="0.16"')
      .replace(/stop-color="#7ef0e2" stop-opacity="0\.72"/g, 'stop-color="#7ef0e2" stop-opacity="0.9"')
      .replace(/stop-color="#13a597" stop-opacity="0\.92"/g, 'stop-color="#13a597" stop-opacity="0.96"')
      .replace(/(960\.0 512\.0Z"[^>]*stroke="#fff[f]*"[^>]*?)\/>/g, '$1 opacity=".16"/>');
  }
  return t.replace(/#(c6fdf6|5cdccf|3fd3c3|b4fbf2|7ef0e2|2fc9ba|13a597|0d7f78|128b82|0c6f68|04443f|1fb3a5)/g, h => teinte(h, couleur));
}

// Dans le dessin ouvert : retire la plaque du fond et son contour (seul), ou leur donne la couleur et le reflet.
function plaquer([seul, sombre]) {
  const svg = document.querySelector('svg'), groupe = svg.querySelector(':scope > g[clip-path]');
  const fond = groupe.firstElementChild, trait = svg.lastElementChild;
  if (seul) { fond.remove(); trait.remove(); groupe.removeAttribute('clip-path'); return; }
  fond.setAttribute('fill', sombre ? '#1d1d1e' : '#ffffff'); fond.removeAttribute('fill-opacity');
  const NS = 'http://www.w3.org/2000/svg', g = document.createElementNS(NS, 'linearGradient');
  g.id = 'bord'; g.setAttribute('x2', '1'); g.setAttribute('y2', '1');
  for (const [o, a] of [[0, .67], [.1875, .41], [.375, .05], [.7, .05], [.85, .23], [1, .39]]) {
    const s = document.createElementNS(NS, 'stop');
    s.setAttribute('offset', o); s.setAttribute('stop-color', '#ffffff'); s.setAttribute('stop-opacity', a); g.append(s);
  }
  svg.querySelector('defs').append(g);
  trait.setAttribute('stroke', 'url(#bord)'); trait.setAttribute('stroke-width', '12');
  trait.removeAttribute('stroke-opacity'); trait.removeAttribute('opacity');
}

(async () => {
  for (const c in COULEURS) console.log(c, teinte('#2ec4b6', c));
  const nav = await chromium.launch(), page = await nav.newPage({ viewport: { width: TAILLE, height: TAILLE } });
  const dessins = fs.readdirSync(__dirname).filter(f => f.endsWith('.svg'));
  for (const sombre of [false, true]) for (const c in COULEURS) {
    const dossier = path.join(SORTIE, (sombre ? 'sombre-' : 'clair-') + c); fs.mkdirSync(dossier, { recursive: true });
    for (const f of dessins) {
      // en clair comme en sombre, les mêmes dessins : seule la plaque change
      let dessin = fs.readFileSync(path.join(__dirname, f), 'utf8');
      // sur la plaque blanche, l'écran translucide du Terminal tournerait au gris : on le veut noir
      if (!sombre && f === 'terminal.svg') dessin = dessin.replace(/(stop-color="#000000" stop-opacity=")[0-9.]+"/g, '$11"');
      let habille = habiller(dessin, true, c);
      // le verre du Store montre la plaque à travers : en clair elle doit y être blanche, sinon le sac reste sombre
      if (!sombre && f === 'store.svg') habille = habille.replace('stop-color="#3b3b3d"', 'stop-color="#ffffff"').replace('stop-color="#171718"', 'stop-color="#dfe6e8"')
        .replace('stop-color="#c6fdf6" stop-opacity="0.58"', 'stop-color="#7ef0e2" stop-opacity="0.82"')
        .replace('stop-color="#3fd3c3" stop-opacity="0.66"', 'stop-color="#13a597" stop-opacity="0.86"');
      const svg = habille.replace('width="1024" height="1024"', `width="${TAILLE}" height="${TAILLE}"`)
        .replace('drop-shadow(0 5px 7px #0003)', 'drop-shadow(0 3px 4px #0003)');
      // Deux images par dessin : « -verre », le dessin seul (le dock et la fenêtre Applications dessinent leur
      // plaque dessous), et l'icône entière avec sa plaque, pour tous les autres endroits.
      for (const [suite, seul] of [['', false], ['-verre', true]]) {
        await page.setContent(`<body style="margin:0;background:transparent;line-height:0;overflow:hidden">${svg}</body>`);
        await page.evaluate(plaquer, [seul, sombre]);
        await page.screenshot({ path: path.join(dossier, 'pontis-' + f.replace('.svg', suite + '.png')), omitBackground: true });
      }
    }
    for (const [suite, [ouv, monte]] of Object.entries(IMAGES)) {
      const svg = habiller(corbeille(true, ouv, monte), false, c).replace('width="1024" height="1024"', `width="${TAILLE}" height="${TAILLE}"`);
      await page.setContent(`<body style="margin:0;background:transparent;line-height:0;overflow:hidden">${svg}</body>`);
      await page.screenshot({ path: path.join(dossier, `pontis-corbeille${suite}.png`), omitBackground: true });
    }
  }
  await nav.close();
})();
