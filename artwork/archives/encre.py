from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from playwright.sync_api import sync_playwright
out=Path('pontis-logos')
paths=[
('Retour','M23 86V17H54A23 23 0 0 1 54 63H48A11 11 0 0 1 48 41H63',8),
('Méandre','M22 86V42A28 28 0 1 1 50 70H37V42A13 13 0 1 1 50 55',7),
('Trait libre','M24 86V18H57A21 21 0 0 1 57 60H46A9 9 0 0 1 46 42H86',8),
('Arcade','M19 86V43A31 31 0 0 1 81 43V59H66V43A16 16 0 0 0 34 43V73L53 54',7),
('Boucle basse','M22 85V18H55A21 21 0 0 1 55 60H23C4 60 7 83 23 83S39 71 39 53V35H55',6),
('Inclinaison','M13 86L30 19H66C94 19 85 60 57 60H39L46 36H67',8),
('Filet','M20 86V15H55A25 25 0 0 1 55 65H44M32 86V27H55A13 13 0 0 1 55 53H44',6),
('Passage','M23 87V18H53A24 24 0 0 1 53 66H40V46Q40 34 52 34T64 46V51',8),
('Liaison','M17 85V17H48A18 18 0 0 1 48 53H36A23 23 0 1 1 59 76H49',7),
('Tandem','M16 85V18H47A19 19 0 1 1 47 56H32M86 32H55A22 22 0 1 0 55 76H86V48H70',7),
('Enlacement','M17 85V18H48A18 18 0 0 1 48 54H36M85 34H50A11 11 0 0 0 50 56H72A11 11 0 0 1 72 78H37',7),
('Relais','M14 82V17H42A23 23 0 0 1 65 40V60H47M86 34H57A22 22 0 1 0 57 78H86V53',7),
('Lacet','M16 83V18H49C76 18 76 54 49 54H36C36 25 84 25 84 54C84 84 36 84 36 54',7),
('Double arc','M17 84V43A25 25 0 1 1 42 68M84 33H57A22 22 0 1 0 57 77H84',7),
('Courant','M19 86V16H49A18 18 0 0 1 49 52H37M82 30H49C31 30 32 47 48 52L68 58C84 63 85 81 66 81H33',6),
('Continu','M16 85V18H49A18 18 0 0 1 49 54H37V49A16 16 0 0 1 53 33H64A22 22 0 1 1 64 77H37',7)]
s=(out/'noir.html').read_text()
ref=ZipFile(out/'Noir.zip').read('Pontis-26.svg').decode()
page=s[:s.index('<main>')].replace('Noir.','Encre.').replace('50 SVG','16 SVG').replace('Noir et blanc','Encre')
page+='''<style>section{grid-template-columns:repeat(4,1fr)}.ref{display:flex;align-items:center;gap:24px;margin-top:20px}.ref svg{width:84px}.ref a{margin-left:auto}h2{margin-top:22px}section button{padding:10px 0}section svg{width:clamp(96px,12vw,140px)}@media(max-width:650px){section{grid-template-columns:repeat(2,1fr)}.ref{gap:8px;font-size:13px}}@media print{.ref{display:none}}</style><div class="ref">'''+ref+'''<b>26　Encre<br>Référence</b><a href="noir.html">Les 50 originaux</a></div>'''
with ZipFile(out/'Encre.zip','w',ZIP_DEFLATED) as z:
 for i,(name,d,w) in enumerate(paths):
  n=('P' if i<8 else 'L')+str(i%8+1)
  if i%8==0:page+='<main><h2>'+('Le P seul' if i==0 else 'Lettres liées')+'<small>PONTIS OS　 /　 ENCRE</small></h2><section>'
  svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><title>Pontis OS {n} · {name}</title><path fill="none" stroke="black" stroke-width="{w}" d="{d}"/></svg>'
  z.writestr('Pontis-'+n+'.svg',svg)
  page+=f'<button onclick="showLogo({i})">{svg}<span><small>{n}</small>　{name}</span></button>'
  if i%8==7:page+='</section></main>'
page+=s[s.index('<dialog>'):].replace('(i+50)%50','(i+16)%16').replace("String(k+1).padStart(2,'0')","b.querySelector('small').innerText").replace("innerText=b.innerText","innerText=b.innerText;d.querySelector('article').innerHTML=svg").replace("d.querySelector('article').innerHTML=svg;d.querySelector('article').innerHTML=svg","d.querySelector('article').innerHTML=svg")
page=page.replace('<article></article>','<div class="comparison">'+ref+'<article></article></div>').replace('</style></head>','</style></head>').replace('<dialog>', '<style>.comparison{display:flex;align-items:center;justify-content:center;gap:15px}.comparison>svg{width:20%}article{width:65%}article svg{width:100%}</style><dialog>')
(out/'encre.html').write_text(page)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 t=b.new_page(viewport={'width':820,'height':1180},has_touch=True)
 t.set_content(page)
 t.pdf(path=str(out/'Encre.pdf'),prefer_css_page_size=True)
 t.locator('section button').last.tap()
 t.locator('footer button').last.tap()
 assert 'P1' in t.locator('dialog span').inner_text()
 t.locator('dialog header button').tap()
 t.evaluate('document.activeElement.blur()')
 t.add_style_tag(content='header nav,.ref a{display:none}section button{gap:6px}section svg{width:116px}')
 t.screenshot(path='shared/Encre.png',full_page=True)
