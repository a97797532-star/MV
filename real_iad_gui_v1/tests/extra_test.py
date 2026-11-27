from pathlib import Path
import base64
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=(ROOT/'index.html').read_text()
css=(ROOT/'style.css').read_text()
js=(ROOT/'app.js').read_text()
gif='data:image/gif;base64,'+base64.b64encode((ROOT/'assets/inspection-cell.gif').read_bytes()).decode()
image='data:image/png;base64,'+base64.b64encode((ROOT/'assets/inspection-cell-still.png').read_bytes()).decode()
html=html.replace('<link rel="stylesheet" href="./style.css" />','<style>'+css+'</style>')
html=html.replace('<script src="./app.js" defer></script>','').replace('./assets/inspection-cell.gif',gif).replace('./assets/inspection-cell-still.png',image)
js=js.replace("const SCENE = './assets/inspection-cell-still.png';",f"const SCENE = '{image}';")
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
 page=b.new_page(viewport={'width':1600,'height':900})
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.set_content(html,wait_until='domcontentloaded');page.add_script_tag(content=js)
 page.click('#intro-start')
 page.wait_for_function("window.__REAL_IAD_DEMO__.getState().result !== null",timeout=14000)
 assert page.locator('#page-inspect').is_visible()
 assert page.locator('#result-label').inner_text().startswith('NG')
 assert page.locator('#heatmap-overlay').evaluate('(el)=>el.classList.contains("show")')
 page.locator('#file-input').set_input_files({'name':'uploaded.png','mimeType':'image/png','buffer':(ROOT/'assets/inspection-cell-still.png').read_bytes()})
 assert page.locator('#upload-warning').is_visible()
 assert not page.locator('#heatmap-overlay').evaluate('(el)=>el.classList.contains("show")')
 assert page.locator('#result-label').inner_text()=='검사 대기'
 print('PASS: full intro animation -> demo result -> user upload suppresses synthetic overlays')
 print('JS errors:',errors)
 b.close()
 if errors:raise RuntimeError(errors)
