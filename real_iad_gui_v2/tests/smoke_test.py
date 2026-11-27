"""Browser smoke test that uses set_content to work in network-restricted runtimes."""
from pathlib import Path
import base64
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/mnt/data')
html=(ROOT/'index.html').read_text()
css=(ROOT/'style.css').read_text()
js=(ROOT/'app.js').read_text()
gif_url='data:image/gif;base64,'+base64.b64encode((ROOT/'assets/inspection-cell.gif').read_bytes()).decode()
image_url='data:image/png;base64,'+base64.b64encode((ROOT/'assets/inspection-cell-still.png').read_bytes()).decode()
html=html.replace('<link rel="stylesheet" href="./style.css" />','<style>'+css+'</style>')
html=html.replace('<script src="./app.js" defer></script>','')
html=html.replace('./assets/inspection-cell.gif',gif_url).replace('./assets/inspection-cell-still.png',image_url)
js=js.replace("const SCENE = './assets/inspection-cell-still.png';",f"const SCENE = '{image_url}';")
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={"width":1600,"height":960},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content(html,wait_until='load')
    page.add_script_tag(content=js)
    page.wait_for_timeout(450)
    assert page.locator('#intro').is_visible()
    page.screenshot(path=str(OUT/'real_iad_gui_intro_preview.png'),full_page=True)
    page.click('#intro-skip')
    assert page.locator('#page-inspect').is_visible()
    page.click('#run-demo')
    page.wait_for_function("window.__REAL_IAD_DEMO__.getState().result !== null",timeout=9000)
    assert page.locator('#result-label').inner_text().startswith('NG')
    assert page.locator('#score-grid .score-card').count()==5
    page.screenshot(path=str(OUT/'real_iad_gui_workbench_preview.png'),full_page=True)
    page.select_option('#scenario','ok')
    page.click('#run-demo')
    page.wait_for_function("window.__REAL_IAD_DEMO__.getState().result === 'OK'",timeout=9000)
    assert 'OK' in page.locator('#result-label').inner_text()
    page.click('[data-page="history"]')
    assert page.locator('#history-list .history-row').count() >= 2
    page.click('[data-page="system"]')
    assert page.locator('#backend-url').input_value()=='http://192.168.20.164:8000'
    print('PASS: intro / NG demo / OK demo / history / API settings')
    print('JS errors:',errors)
    browser.close()
    if errors:raise RuntimeError(errors)
