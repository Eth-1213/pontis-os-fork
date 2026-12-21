from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page(viewport={'width':1024,'height':768},has_touch=True)
 p.set_default_timeout(2000)
 p.on('pageerror',lambda e:print(e))
 p.set_content(Path('pontis-logos/quicksearch-v5.html').read_text())
 assert not p.locator('[aria-label="Lanceur"]').count()
 p.locator('.qs-trigger').tap()
 p.wait_for_timeout(300)
 f=p.locator('#qs-input')
 p.screenshot(path='shared/qs5.png')
 assert p.locator('#qs-list').evaluate('el=>getComputedStyle(el).display')=='block'
 for name in ['apps','files']:
  p.locator('#qs-'+name).tap()
  print(p.locator('#qs-list').inner_text())
  assert p.locator('#qs-list').evaluate('el=>getComputedStyle(el).display')=='grid'
  p.screenshot(path='shared/qs5-'+name+'.png')
  p.locator('#qs-back').tap()
 f.fill('notes')
 p.locator('#qs-apps').tap()
 assert p.locator('.qs-name').all_text_contents()==['Notes']
 p.locator('#qs-back').tap()
 assert f.input_value()=='notes'
 p.locator('#qs-files').tap()
 assert p.locator('.qs-name').all_text_contents()==['Notes de projet.md']
 f.press('Enter')
 assert p.evaluate('v')==3
 p.wait_for_timeout(530)
 p.locator('.pin[aria-label="Apps"]').tap()
 p.locator('#qs-option-0').tap()
 assert p.evaluate('v')==3
 p.set_viewport_size({'width':390,'height':780})
 p.keyboard.press('Control+k')
 p.locator('#qs-apps').tap()
 p.locator('.qs-name',has_text='Firefox').tap()
 assert p.evaluate('v')==5
 print('OK')
