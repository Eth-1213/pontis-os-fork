from playwright.sync_api import sync_playwright
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parent
html=(root/'index.html').read_text().replace('<script src="icons.js"></script>','<script>'+(root/'icons.js').read_text()+'</script>')
Path('Mac.html').write_text(html)
sheet=Image.new('RGB',(1512,1580),'#10151d')
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 page=browser.new_page(viewport={'width':1440,'height':948})
 page.on('pageerror',lambda e:print(e))
 page.set_content(html)
 for i in range(6):
  page.evaluate(f'n={i};render()')
  name=page.title()
  print(name)
  path=f'{36+i}.png'
  page.locator('main').screenshot(path=path)
  x,y=24+i%2*744,24+i//2*520
  sheet.paste(Image.open(path).resize((720,450),Image.Resampling.LANCZOS),(x,y))
  ImageDraw.Draw(sheet).text((x,y+462),name,'white',font=ImageFont.truetype('DejaVuSans-Bold.ttf',26))
sheet.save('Mac.jpg',quality=96)
sheet.thumbnail((650,1130));sheet.save('/tmp/ponts.png')
