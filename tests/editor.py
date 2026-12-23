"""Read and preview the app without saving edits to the main workspace."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import *
with isolated(17825) as (folder,url),browser() as browser:
    pg=browser.new_page(viewport={'width':1280,'height':800})
    errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
    pg.goto(url);pg.locator('#list .selected').wait_for()
    pg.locator('#copy').click()
    assert pg.locator('#ai').is_disabled()
    pg.locator('#rule').click()
    pg.locator('#confirm').wait_for()
    assert '看看这款' in pg.locator('#candidate').inner_text()
    pg.locator('#cancel').click()
    pg.locator('[data-key=volume]').fill('66')
    pg.locator('[data-key=music]').fill('0')
    pg.locator('[data-key=voice]').select_option('2')
    until(pg,"document.querySelector('#saveState').innerText.includes('已保存')")
    pg.reload()
    pg.locator('#list .selected').wait_for()
    assert pg.locator('[data-key=volume]').input_value()=='66'
    assert pg.locator('[data-key=voice]').input_value()=='2'
    assert pg.locator('[data-key=music]').input_value()=='0'
    until(pg,"document.querySelector('#duration').innerText!=='--:--'",timeout=105000)
    pg.locator('#listen').click()
    until(pg,"document.querySelector('#sound').currentTime>.28")
    pg.locator('#play').click()
    pg.locator('[data-key=price]').fill('invalid')
    pg.locator('#undo').click()
    assert pg.locator('[data-key=price]').input_value()=='¥ 12.90'
    pg.locator('[data-key=name]').fill('春日清爽无糖柑橘气泡水礼盒限定装家庭分享组合')
    pg.locator('[data-key=brand]').fill('MUSE · COLLECTION TWENTY SIX')
    pg.locator('[data-key=price]').fill('€ 1,200.50')
    until(pg,"document.querySelector('#saveState').innerText.includes('已保存')")
    pg.wait_for_timeout(500)
    pg.screenshot(path=qa/'long-name.png')
    assert not errors,errors
    print('Passed offline text draft and disabled AI, volume, music, actual alternate voice playback after refresh, invalid price recovery, long title, euro price.')
