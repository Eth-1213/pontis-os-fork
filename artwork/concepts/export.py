from playwright.sync_api import sync_playwright
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json,re
root=Path(__file__).parent.resolve()
out=Path('Pontis')
out.mkdir(exist_ok=True)
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 page=browser.new_page(viewport={'width':1440,'height':900})
 page.on('pageerror',lambda e:print(e))
 page.set_content((root/"index.html").read_text().replace('<script src="icons.js"></script>',"<script>"+(root/"icons.js").read_text()+"</script>"))
 sheet=Image.new('RGB',(2700,1960),'#13151a')
 draw=ImageDraw.Draw(sheet)
 for i in range(25):
  page.evaluate(f'n={i};render()')
  name=page.title()
  print(name,flush=True)
  path=out/f'{i+1:02}.png'
  page.screenshot(path=path)
  x,y=i%5*536+22,i//5*388+22
  sheet.paste(Image.open(path).resize((512,320),Image.Resampling.LANCZOS),(x,y))
  draw.text((x,y+330),name,'white',font=ImageFont.truetype('DejaVuSans-Bold.ttf',23))
 sheet.save(out.parent/'Pontis-25.jpg',quality=95)
 sheet.thumbnail((1080,800));sheet.save('/tmp/check.png')
html=(root/'index.html').read_text().replace('<script src="icons.js"></script>',"<script>"+(root/'icons.js').read_text()+"</script>")
html=html.replace('<main>', '<div style="height:50px;text-align:center;padding:10px"><button onclick="step(-1)">←</button> <select style="padding:6px" onchange="n=+this.value;render()"></select> <button onclick="step(1)">→</button></div><main>').replace('innerHeight/900','(innerHeight-50)/900').replace('function render(){',"""const picker=document.querySelector('select')
picker.innerHTML=themes.map((s,i)=>'<option value="'+i+'">'+(i+1)+' / 25 — '+s.split(' ')[0]+'</option>').join('')
function step(d){n=(n+d+25)%25;render()}
function render(){picker.value=n;""")
(out.parent/'Pontis.html').write_text(html)
