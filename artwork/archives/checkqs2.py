from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page(viewport={'width':1024,'height':768},has_touch=True)
 p.set_default_timeout(2000)
 p.on('pageerror',lambda e:print(e))
 p.set_content(Path('pontis-logos/quicksearch-v2.html').read_text())
 p.locator('.qs-trigger').tap()
 p.wait_for_timeout(300)
 p.screenshot(path='shared/QuickSearch-v2.png')
 f=p.locator('#qs-input')
 f.fill('reglages')
 print(p.locator('#qs-list').inner_text())
 f.fill('2*(3,5+1)')
 assert p.locator('#qs-list').inner_text().startswith('9')
 f.fill('fire')
 f.press('Enter')
 p.wait_for_timeout(560)
 assert p.evaluate('v')==5
 p.keyboard.press('Control+k')
 f.press('Escape')
 assert p.evaluate('v')==5
 p.keyboard.press('Alt+Space')
 f.fill('android')
 p.locator('#qs-option-0').tap()
 assert p.evaluate('v')==9
 p.locator('.qs-trigger').tap()
 f.fill('doc')
 f.press('Enter')
 assert p.evaluate('v')==3
 p.locator('.qs-trigger').tap()
 f.fill('reglage')
 f.press('ArrowDown')
 f.press('Enter')
 assert p.evaluate('v')==4
 print('OK')
