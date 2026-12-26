// La corbeille du dock : même verre teinté que les autres icônes, sans tuile.
// ouv : ouverture du couvercle (0 fermée, 1 ouverte, un peu plus pendant le rebond) ; monte : sortie des papiers (0 à 1).
const VERRE = 'M222 508Q220 460 270 460H754Q804 460 802 508L762 870Q756 938 688 938H336Q268 938 262 870Z';
const FOND = 'M208 370q0-56 56-56h496q56 0 56 56l-40 430q-6 56-64 56H312q-58 0-64-56Z';
const COUVERCLE = 'M170 262Q170 198 234 198H790Q854 198 854 262Q854 326 790 326H234Q170 326 170 262Z';

function corbeille(sombre, ouv, monte) {
  const k = `c${sombre ? 1 : 0}`;
  const degrade = (id, a, b, oa = 1, ob = 1) => `<linearGradient id="${k}${id}" x1="0" y1="0" x2="0" y2="1">` +
    `<stop offset="0" stop-color="${a}" stop-opacity="${oa}"/><stop offset="1" stop-color="${b}" stop-opacity="${ob}"/></linearGradient>`;
  const ombre = (id, dy, flou, o) => `<filter id="${k}${id}" x="-60%" y="-90%" width="220%" height="300%">` +
    `<feDropShadow dx="0" dy="${dy}" stdDeviation="${flou}" flood-color="#001018" flood-opacity="${o}"/></filter>`;
  const feuille = (x, y, a, c) => `<g transform="rotate(${a} ${x + 105} ${y + 200})"><rect x="${x}" y="${y}" width="210" height="400" rx="26" ` +
    `fill="${c}" stroke="#0d7f78" stroke-opacity=".28" stroke-width="7" filter="url(#${k}f1)"/></g>`;
  const traits = (x, y, a, longueurs) => `<g transform="rotate(${a} ${x + 105} ${y + 200})" stroke="#1fb3a5" stroke-width="26" stroke-linecap="round">` +
    longueurs.map((l, i) => `<path d="M${x + 40} ${y + 54 + i * 58}h${l}"/>`).join('') + '</g>';
  const papiers = monte > 0 ? `<g clip-path="url(#${k}c3)"><g transform="translate(0 ${((1 - monte) * 190).toFixed(1)})">` +
    feuille(272, 400, -12, '#ffffff') + traits(272, 400, -12, [100, 130, 80]) +
    feuille(548, 318, 11, '#ffffff') + '<g transform="rotate(11 653 518)"><rect x="584" y="352" width="138" height="112" rx="18" fill="#2fc9ba"/></g>' +
    feuille(410, 356, -2, '#fdfefe') + traits(410, 356, -2, [120, 130, 90]) + '</g></g>' : '';
  const reflet = `<path d="${FOND}" fill="url(#${k}d)"/>${papiers}`;     // ce que le verre floute
  // teintée partout : une forme pleine derrière chaque plaque, puis le même verre de haut en bas
  const plaque = (d, clip, flou) => `<path d="${d}" fill="url(#${k}d)" filter="url(#${k}vo)"/><g clip-path="url(#${k}${clip})">` +
    `<path d="${d}" fill="url(#${k}d)"/><g filter="url(#${k}flou)">${flou}</g><path d="${d}" fill="url(#${k}v)"/></g>` +
    `<path d="${d}" fill="none" stroke="url(#${k}l)" stroke-width="12"/>`;
  const poignee = `<path d="M408 200v-30q0-62 64-62h80q64 0 64 62v30" fill="none" stroke="url(#${k}d)" stroke-width="48" stroke-linecap="round"/>`;
  const dessus = `<g transform="translate(0 110)"><g transform="rotate(${(-22 * ouv).toFixed(2)} 200 300)">` +
    poignee + plaque(COUVERCLE, 'c2', reflet + poignee) + '</g></g>';
  const barres = [362, 486, 610].map(x => `<rect x="${x}" y="562" width="52" height="280" rx="26" fill="#fff" opacity=".92" filter="url(#${k}f2)"/>`).join('');
  const contour = [[0, .67], [.1875, .41], [.375, .12], [.7, .12], [.85, .23], [1, .39]]      // le trait des autres icônes
    .map(([o, a]) => `<stop offset="${o}" stop-color="#ffffff" stop-opacity="${a}"/>`).join('');
  const defs = degrade('d', '#2fc9ba', '#0d7f78') + degrade('v', '#7ef0e2', '#13a597', .45, .5) +
    `<linearGradient id="${k}l" x1="0" y1="0" x2="1" y2="1">${contour}</linearGradient>` +
    `<filter id="${k}flou" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="24"/></filter>` +
    ombre('f1', 8, 10, .25) + ombre('f2', 6, 10, .2) + ombre('vo', 14, 18, .30) +
    `<clipPath id="${k}c1"><path d="${VERRE}"/></clipPath><clipPath id="${k}c2"><path d="${COUVERCLE}"/></clipPath>` +
    `<clipPath id="${k}c3"><path d="M180 0H844V508L762 870Q756 938 688 938H336Q268 938 262 870L180 508Z"/></clipPath>`;
  // fermée, elle remplit la même hauteur que les autres icônes ; ouverte, le corps se tasse un peu pour loger le couvercle
  const sx = 1.24 - .04 * ouv, sy = 1.2 - .172 * ouv, cx = -512 + 36 * ouv;
  return `<svg width="1024" height="1024" viewBox="0 0 1024 1024"><defs>${defs}</defs>` +
    `<g transform="translate(512 958) scale(${sx.toFixed(4)} ${sy.toFixed(4)}) translate(${cx.toFixed(1)} -938)">` +
    `${dessus}${papiers}${plaque(VERRE, 'c1', reflet)}${barres}</g></svg>`;
}

// Les images de l'animation, dans l'ordre : le couvercle s'ouvre, puis les papiers montent.
const IMAGES = {
  '': [0, 0], '-pleine': [1, 1],
  '-a1': [.2, 0], '-a2': [.45, 0], '-a3': [.7, 0], '-a4': [.92, 0], '-a5': [1.12, 0], '-a6': [1, 0],
  '-p1': [1, .35], '-p2': [1, .75], '-p3': [1, 1.1],
};

module.exports = { corbeille, IMAGES };
