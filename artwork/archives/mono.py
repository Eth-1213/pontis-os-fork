from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from playwright.sync_api import sync_playwright
out=Path('pontis-logos')
def f(d):return '<path fill-rule="evenodd" d="'+d+'"/>'
def l(d,w=5):return f'<path d="{d}" fill="none" stroke="black" stroke-width="{w}"/>'
def rot(s,a):return f'<g transform="rotate({a} 50 50)">{s}</g>'
def rep(s,n):return ''.join(rot(s,360*i/n) for i in range(n))
def circ(x,y,r):return f'M{x-r} {y}a{r} {r} 0 1 1 {2*r} 0a{r} {r} 0 1 1 {-2*r} 0'
def bars(d,n,x=0,y=0):return ''.join(f'<g transform="translate({x*i} {y*i})">{d}</g>' for i in range(n))
m=[]
def a(n,s):m.append((n,f(s) if s.startswith('M') else s))
a('Pilier','M17 90V12H57A28 28 0 1 1 57 68H45V53H55A13 13 0 1 0 42 40V78ZM28 20H57A20 20 0 0 1 57 60H52V57H57A17 17 0 0 0 57 23H31V77L28 79Z')
a('Équerre','M15 87V13H85V64H45V44H65V33H35V87Z')
a('Folio','M12 12H53C95 12 95 61 55 61H39V81L55 86V88H12V86L22 82V18L12 14ZM39 16V57H48C72 57 72 16 48 16Z')
a('Falaise','M15 84L36 13H68L31 84ZM76 13Q98 62 47 65Z')
a('Taille','M20 88V12H64L84 32V50L66 68H45L62 51V31H40V68Z')
a('Ligne de fuite',bars(l('M16 84L36 16',5),3,9)+l('M59 16H63A19 19 0 0 1 63 54H54M57 25H63A10 10 0 0 1 63 45H52',5))
a('Empreinte','M14 86V14H49C99 14 99 68 49 68H39V86ZM39 27V55H48C66 55 66 27 48 27Z')
a('Contreforme',f(circ(50,50,41)+'M29 78V24H55A18 18 0 1 1 55 60H42V71ZM42 36V48H55A6 6 0 0 0 55 36Z'))
a('Arc brisé','M17 88V31L50 10L83 31V52L50 72L39 65L66 48V37L50 27L34 37V78Z')
a('Plume','M17 90Q32 58 32 12H56C104 12 84 68 45 63C75 55 76 19 52 19Q49 80 17 90Z')
a('Clé de voûte','M8 75V25H38L41 39Q19 45 19 75ZM92 75V25H62L59 39Q81 45 81 75ZM43 21H57L54 43H46Z')
a('Deux rives','M6 77V60Q34 51 47 18V77H38V51Q27 66 6 77ZM94 77V60Q66 51 53 18V77H62V51Q73 66 94 77Z')
a('Pont neuf','M6 72V33H94V72H86V57A8 8 0 0 0 70 57V72H63V54A13 13 0 0 0 37 54V72H30V57A8 8 0 0 0 14 57V72ZM6 26H94V30H6Z')
a('Suspendu',l('M7 69H93M27 77V19M73 77V19',6)+l('M7 56L27 26Q50 85 73 26L93 56M39 48V69M61 48V69M50 55V69',3))
a('Colonnade',bars(f('M10 77V41L19 37V77Z'),5,18)+f('M7 37L93 10V21L7 43Z'))
a('Seuil','M13 84V52A37 37 0 0 1 87 52V84H13ZM32 84H68V50A18 18 0 0 0 32 50Z M40 84L58 54V84Z')
a('Convergence',l('M7 71H93M40 81L57 13',6)+''.join(l(f'M{9+i*10} 69L{56-i} {18+i*6}L{91-i*8} 69',2.6) for i in range(3)))
a('Galerie',''.join(l(f'M{10+i} 80V55A{40-i} {40-i} 0 0 1 {90-i} 55V80',5) for i in range(0,32,8)))
a('Marée','M8 46Q50 1 92 46V61Q50 24 8 61ZM8 69Q50 34 92 69Q50 51 8 69ZM23 78Q50 62 77 78Z')
a('Perspective','M14 84V27L70 10V22L30 35V78ZM39 74V42L86 27V84L70 79V47L53 52V69Z')
a('Ligature',f('M11 81V17H44A20 20 0 0 1 64 37H51A8 8 0 0 0 43 29H24V81Z')+l(circ(63,58,21),12))
a('Sceau',f(circ(50,50,40)+circ(50,50,34)+'M33 76V26H54A16 16 0 1 1 54 58H43V76ZM43 35V49H54A7 7 0 1 0 54 35Z'))
a('Duo',rep(f('M13 77V15H46V55H30V42H35V28H25V77Z'),2))
a('Pliage',rep(f('M12 15H47V70L33 56V29H12Z'),2))
a('Italique',f('M7 80L25 20H47Q71 20 56 45Q48 56 28 56L20 80ZM31 45Q48 45 46 31H35Z')+l('M66 46C96 28 94 70 70 75Q48 78 60 53',10))
a('Encre',l('M18 83V19H48C78 19 78 53 48 53H35M83 34H52C31 34 30 65 50 65H67Q84 65 84 79',7))
a('Raccord',rep(l('M15 74V16H45V44H27',8),2))
a('Matrice',f('M11 82V18H49V56H24V82ZM24 30V44H37V30ZM55 82V44H91V82ZM66 71H80V55H66Z'))
a('Gravure',l('M24 80V20H49A16 16 0 1 1 49 52H35M79 44Q61 31 49 42T63 62Q88 68 73 80T41 76',5)+f('M14 17H38V22H14ZM14 78H36V83H14Z'))
a('Écho',f('M9 80V18H28A23 23 0 1 1 28 64H23V80ZM23 31V51H28A10 10 0 0 0 28 31ZM57 18Q94 18 94 50T57 82V70Q80 70 80 50T57 30Z'))
a('Entaille',rep(f('M12 12H48V25H25V48H12Z'),4)+rot(f('M38 38H62V62H38Z'),45))
a('Détroit',rep(f('M10 75V25H62L46 39H25V60Z'),2))
a('Décalage',bars(f('M10 61L39 32V49L10 78Z'),4,17))
a('Ruban de Möbius',rep(f('M13 50L34 14H76L68 28H42L21 64Z'),3))
a('Coulisse',rep(f('M13 14H42V46H30V26H13Z'),4))
a('Passage libre',rep(l('M38 30H14V70H38',10),2)+f('M32 55L68 33V45L32 67Z'))
a('Charnière',rep(f('M12 48V13H47ZM50 13H86L50 48Z'),2))
a('Étreinte',rep(l('M42 80H38A27 27 0 0 1 38 26H49V60',9),2))
a('Couronne',rep(f('M50 6L62 28L54 38L45 18Z'),8))
a('Diagonale',rot(rep(f('M14 46V25H86V46H70V39H30V46Z'),2),-40))
a('Sillage',''.join(l(f'M10 {43+9*i}Q31 {14+9*i} 50 {40+9*i}T90 {37+9*i}',5) for i in range(4)))
a('Négatif',f(circ(50,50,40)+'M18 58Q50 5 82 58Q50 28 18 58ZM26 69Q50 42 74 69Q50 56 26 69Z'))
a('Bloc',f('M10 30L48 10V47L10 67ZM54 10L90 30V68L54 48ZM15 71L51 53L86 72L50 91ZM35 71L50 79L65 71L50 64Z'))
a('Fréquence',''.join(l(f'M{10+8*i} {50-h}v{h*2}',4) for i,h in enumerate([8,16,26,34,23,12,23,34,26,16,8])))
a('Facettes',rep(f('M50 6L69 25L50 45L35 30Z'),4))
a('Transit',rep(f('M12 20H73L88 35H27ZM27 40H73L83 48H35Z'),2))
a('Méridien',l(circ(50,50,37),5)+l('M50 13C15 30 15 70 50 87C85 70 85 30 50 13ZM13 50H87M50 13V87',4))
a('Lentille',rep(f('M7 50Q50 -10 93 50Q50 20 7 50Z'),2)+f(circ(50,50,10)))
a('Spirale',l('M10 87V13H87V87H22V25H75V75H34V37H63V63H46V49',6))
a('Unisson',rep(f('M50 11C37 5 20 14 20 30Q20 42 36 50Q26 28 50 11Z'),4)+rot(f('M42 42H58V58H42Z'),45))
assert len(m)==50
groups=['La lettre P','Architecture','Initiales','Assemblages','Signes abstraits']
page="""<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Pontis OS — Noir et blanc</title><style>
*{box-sizing:border-box}body{--bg:white;--ink:black;--line:#ccc;margin:auto;max-width:1400px;padding:4vw;color:var(--ink);background:var(--bg);font:16px Arial,sans-serif}body.dark{--bg:#111;--ink:white;--line:#444}.dark svg{filter:invert(1)}
header,nav,footer,h2{display:flex;align-items:center;justify-content:space-between;gap:15px;flex-wrap:wrap}h1{font-size:clamp(44px,6vw,90px);letter-spacing:-.075em;margin:0}nav{gap:6px}button,a{font:inherit;color:inherit;background:none;border:1px solid var(--line);cursor:pointer;padding:12px;text-decoration:none}button:hover,a:hover{border-color:currentColor}
h2{border-top:2px solid;padding-top:16px;letter-spacing:-.03em;margin:50px 0 15px}small{font:14px monospace;letter-spacing:0}section{display:grid;grid-template-columns:repeat(5,1fr);gap:6px}section button{display:grid;border-color:transparent;place-items:center;gap:15px;padding:20px 0}svg{width:clamp(80px,10vw,140px);display:block}dialog{width:min(94vw,530px);border:none;color:inherit;background:var(--bg);padding:26px}dialog::backdrop{background:#555b}article svg{margin:32px auto;width:220px}aside{display:flex;align-items:center;justify-content:center;gap:16px;margin-bottom:40px}aside svg{width:32px}strong{font-size:30px;letter-spacing:-.06em}footer{gap:6px}footer a{background:var(--ink);color:var(--bg)}
@media(max-width:680px){section{grid-template-columns:repeat(2,1fr)}}
@page{size:1100px 680px;margin:0}
@media print{body{padding:0}header,dialog{display:none}main{padding:50px;break-after:page}h2{margin-top:0}svg{width:140px}}
</style><header><h1>Pontis OS</h1><nav><button onclick="document.body.classList.toggle('dark')">Inverser</button><a href="Noir.pdf">PDF</a><a href="Noir.zip">50 SVG</a></nav></header>"""
with ZipFile(out/'Noir.zip','w',ZIP_DEFLATED) as z:
 for i,(name,s) in enumerate(m):
  n=f'{i+1:02}'
  if not i%10:page+=f'<main><h2>{groups[i//10]}<small>PONTIS OS　 /　 {n} — {i+10}</small></h2><section>'
  svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><title>Pontis OS {n} · {name}</title>{s}</svg>'
  z.writestr(f'Pontis-{n}.svg',svg)
  page+=f'<button onclick="showLogo({i})">{svg}<span><small>{n}</small>　{name}</span></button>'
  if i%10==9:page+='</section></main>'
page+="""<dialog><header><span></span><button onclick="d.close()">Fermer ×</button></header><article></article><aside></aside><footer><button onclick="showLogo(k-1)">←</button><a>SVG</a><button onclick="showLogo(k+1)">→</button></footer></dialog>
<script>
const d=document.querySelector('dialog'),buttons=document.querySelectorAll('section button')
let k=0
function showLogo(i){
 k=(i+50)%50
 const b=buttons[k],svg=b.querySelector('svg').outerHTML
 d.querySelector('span').innerText=b.innerText
 d.querySelector('article').innerHTML=svg
 d.querySelector('aside').innerHTML=svg+'<strong>Pontis OS</strong>'
 let a=d.querySelector('a')
 a.href='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg)
 a.download='Pontis-'+String(k+1).padStart(2,'0')+'.svg'
 if(!d.open)d.showModal()
}
onkeydown=e=>{if(d.open&&['ArrowLeft','ArrowRight'].includes(e.key))showLogo(k+(e.key==='ArrowLeft'?-1:1))}
</script></html>"""
(out/'noir.html').write_text(page)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 t=b.new_page(viewport={'width':820,'height':1180},has_touch=True)
 t.set_content(page)
 t.pdf(path=str(out/'Noir.pdf'),prefer_css_page_size=True)
 assert t.evaluate('document.body.scrollWidth<=innerWidth')
 t.locator('section button').first.tap()
 t.locator('footer button').last.tap()
 assert '02' in t.locator('dialog span').inner_text()
 t.locator('dialog header button').tap()
 t.evaluate('document.activeElement.blur()')
 t.add_style_tag(content='header nav{display:none}section button{padding:7px 0;gap:4px}h2{margin:20px 0 6px;font-size:17px;padding-top:6px}span,small{font-size:12px}')
 t.screenshot(path='shared/Noir.png',full_page=True)
