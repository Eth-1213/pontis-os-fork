from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page(viewport={'width':820,'height':1180},has_touch=True)
 p.set_default_timeout(2400)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.route('https://test.local/**',lambda route:route.fulfill(content_type='text/html',body=Path('pontis-logos/quicksearch-v2.html').read_text()))
 p.goto('https://test.local/#quicksearch')
 f=p.locator('#qs-input')
 for term,want in [('firfeox','Firefox'),('spoitfy','Spotify'),('12 km en m','12000 m'),('20 °C en °F','68 °F'),('2,5 kg en g','2500 g'),('9/0','Aucun résultat'),('luminosite','Intensité')]:
  f.fill(term)
  assert want in p.locator('#qs-list').inner_text(),term
 p.locator('#qs-preview input').fill('42')
 assert p.evaluate('brightness')=='42'
 f.fill('couleur')
 p.locator('.palette button').nth(2).tap()
 assert p.evaluate('color')=='#ffc1da'
 f.fill('krita')
 p.locator('.star').tap()
 p.reload()
 p.get_by_text('Favoris',exact=True).tap()
 assert 'Krita' in p.locator('#qs-list').inner_text()
 p.locator('.star').tap()
 assert p.locator('#qs-list [role=option]').count()==0
 p.set_viewport_size({'width':390,'height':760})
 p.get_by_text('Tout',exact=True).tap()
 f.fill('vlc')
 p.locator('.qs-more').tap()
 assert p.locator('#qs-preview').is_visible()
 p.locator('.primary').tap()
 assert p.evaluate('v')==7
 assert not errors,errors
 print('OK')
