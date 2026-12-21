from pathlib import Path
from playwright.sync_api import sync_playwright
s=Path('P1-noir.svg').read_text()
items=[('P1','Original',s),('A','Trait plus fin',s.replace('width="8"','width="7"')),('B','Angle adouci',s.replace('V17H54','V25Q23 17 31 17H54')),('C','Retour raccourci',s.replace('H63','H57')),('D','Boucle resserrée',s.replace('H48A11 11 0 0 1 48 41','H48A9 9 0 0 1 48 45'))]
page="""<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Pontis OS — P1</title>
<style>*{box-sizing:border-box}body{margin:auto;max-width:1250px;padding:4vw;font:16px Arial,sans-serif}header,nav{display:flex;justify-content:space-between;align-items:center;gap:12px}h1{font-size:36px;letter-spacing:-2px;margin:0}header{border-bottom:2px solid;padding-bottom:18px}section{display:grid;grid-template-columns:repeat(5,1fr);gap:4px;margin:24px 0}button,a{background:none;border:0;color:inherit;font:inherit;padding:10px;cursor:pointer}section button{padding:16px 0 22px}section button:first-child{background:#eee}svg{width:85%;display:block;margin:0 auto 18px}b,small{display:block}small{margin-top:8px;font-size:clamp(12px,1.6vw,16px)}article{display:flex;border-top:1px solid #999;margin-top:24px;text-align:center}div{flex:1;padding:22px 0}div svg{max-width:260px}body.dark{background:#101010;color:white}.dark svg{filter:invert(1)}.dark section button:first-child{background:#292929}button[aria-pressed=true]{outline:2px solid}nav button{border:1px solid}p{text-align:center}@media(max-width:650px){section{grid-template-columns:repeat(2,1fr)}section button:first-child{grid-column:span 2}section svg{width:110px}h1{font-size:27px}}</style>
<header><h1>Pontis OS</h1><span>P1　 /　 Variantes</span></header><section>"""
for i,(label,name,svg) in enumerate(items):
 svg=svg.replace('P1 · Retour','P1 · '+label+' '+name)
 Path('Retour-'+label+'.svg').write_text(svg)
 page+=f'<button onclick="selectMark({i})">{svg}<b>{label}</b><small>{name}</small></button>'
page+='''</section><nav><button onclick="document.body.classList.toggle('dark')">Inverser</button><a download>SVG</a></nav><p>Touche une variante pour la comparer au P1.</p><article></article><script>
const marks=[...document.querySelectorAll("section button")]
function selectMark(i){
 i=i||2
 marks.forEach((m,j)=>m.setAttribute("aria-pressed",i===j))
 document.querySelector("article").innerHTML=[0,i].map(j=>"<div>"+marks[j].innerHTML+"</div>").join("")
 document.querySelector("a").href="Retour-"+marks[i].querySelector("b").textContent+".svg"
}
selectMark(2)
</script>'''
Path('variantes.html').write_text(page)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 t=b.new_page(viewport={'width':820,'height':1180},has_touch=True)
 t.set_content(page)
 for i in range(1,5):
  t.locator('section button').nth(i).tap()
  assert t.locator('article b').last.inner_text()==items[i][0]
 t.set_content(page)
 t.add_style_tag(content='nav,p,article{display:none}button[aria-pressed=true]{outline:none}section{margin-bottom:0}')
 t.set_viewport_size({'width':1100,'height':430})
 t.screenshot(path='../shared/P1-variantes.png')
