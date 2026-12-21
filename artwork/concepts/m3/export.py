import base64
from playwright.sync_api import sync_playwright
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parent
html=(root/'index.html').read_text().replace('<script src="icons.js"></script>','<script>'+(root/'icons.js').read_text()+'</script>')
html=html.replace('flex.woff2','data:font/woff2;base64,'+base64.b64encode((root/'flex.woff2').read_bytes()).decode())
Path('M3.html').write_text(html)
sheet=Image.new('RGB',(2700,1960),'#13151a')
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 page=browser.new_page(viewport={'width':1440,'height':954})
 page.on('pageerror',lambda e:print(e))
 page.set_content(html)
 page.evaluate('document.fonts.ready')
 for i in range(25):
  n,v=divmod(i,5)
  page.evaluate(f'n={n};v={v};render()')
  name=page.title()
  path=f'{47+n}-{v+1}.png'
  page.locator('main').screenshot(path=path)
  x,y=v*536+22,n*388+22
  sheet.paste(Image.open(path).resize((512,320),Image.Resampling.LANCZOS),(x,y))
  ImageDraw.Draw(sheet).text((x,y+330),name,'white',font=ImageFont.truetype('DejaVuSans-Bold.ttf',21))
  if v==4:
   strip=Image.new('RGB',(1440,4500))
   for j in range(5):strip.paste(Image.open(f'{47+n}-{j+1}.png'),(0,j*900))
   strip.save(f'{47+n}.jpg',quality=95)
sheet.save('M3.jpg',quality=96)
sheet.thumbnail((1200,900));sheet.save('/tmp/brume.png')
