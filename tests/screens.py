import sys
from render import browser,ROOT
with browser() as b:
    pg=b.new_page()
    pg.on('pageerror',lambda e:print('ERROR',e))
    pg.on('console',lambda m:print(m.type,m.text) if m.type in ('warning','error') else None)
    pg.goto('http://127.0.0.1:7821/')
    pg.wait_for_timeout(900)
    print(pg.locator('body').aria_snapshot()[:440])
    for w,h in [(1440,900),(1280,800),(390,844)]:
        pg.set_viewport_size({'width':w,'height':h})
        pg.wait_for_timeout(350)
        pg.screenshot(path=ROOT/f'qa/screen-{w}.png',full_page=True)
        print(w,pg.evaluate('[document.documentElement.scrollWidth,document.documentElement.scrollHeight,document.querySelector("#screen").getBoundingClientRect().height]'))
