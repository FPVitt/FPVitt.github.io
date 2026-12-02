import os
import urllib.request
from playwright.sync_api import sync_playwright
B="http://127.0.0.1:8099"
def mock(p): urllib.request.urlopen(B+p).read()
with sync_playwright() as p:
    br=p.chromium.launch(channel="chrome",args=["--lang=en-US"],env={**os.environ,"LC_ALL":"en_US.UTF-8","LANG":"en_US.UTF-8","LANGUAGE":"en_US"})
    mock("/mock/set?name=lost"); mock("/mock/adv?on=0"); mock("/mock/rec?mode=1")
    ctx=br.new_context(viewport={"width":400,"height":860},device_scale_factor=2,is_mobile=True,has_touch=True,locale="en-US")
    ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.querySelectorAll('input[data-k]').forEach(e=>{e.type='text'}))")   # show 0.3, not the machine's 0,3
    ctx.add_init_script("try{localStorage.setItem('camsel','d45e1a7c029b')}catch(e){}")
    pg=ctx.new_page(); pg.goto(B+"/"); pg.wait_for_timeout(900); pg.click('nav#tabs button[data-t="osd"]'); pg.wait_for_timeout(700)
    pg.add_style_tag(content="nav#tabs{position:static!important} footer{position:static!important}")
    pg.uncheck("#osdsim"); pg.wait_for_timeout(300)            # 0.3.4: the preview starts with "a connected camera" ticked
    pg.locator("#osdscreen").first.screenshot(path="shots/osd_lost.png")
    pg.check("#osdsim"); pg.wait_for_timeout(300)
    pg.locator("#osdscreen").first.screenshot(path="shots/osd_sim.png")
    br.close()
