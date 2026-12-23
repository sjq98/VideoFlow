"""CSV, image matching, validation, queued failure recovery, download and deletion in Chrome."""
from pathlib import Path
import sys,csv,datetime,zipfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import *
from PIL import Image
started=time.monotonic()
steps=[]
def note(text):
    s=f'+{time.monotonic()-started:.1f}s  {text}'
    print(s,flush=True);steps.append(s)
    (qa/'workflow.txt').write_text('\n'.join(steps),'utf8')
with isolated(17824) as (folder,url),browser() as b:
    note(datetime.datetime.now().astimezone().isoformat()+' Chrome '+b.version)
    page=b.new_page(viewport={'width':1280,'height':800})
    page.set_default_timeout(12000)
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(url);page.locator('#list .selected').wait_for()
    table=folder/'invalid-and-good.csv'
    rows=list(csv.reader((SAMPLES/'catalog.csv').read_text('utf-8-sig').splitlines(keepends=True)))
    rows[1][8]='mine.png';rows[1][0]='VF01'
    with table.open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.writer(f);writer.writerows([rows[0],rows[2],rows[1],rows[1],['','invalid'],['bad','invalid','invalid','-12']])
    with Image.open(SAMPLES/'VF01.jpg') as im:im.resize((675,1200)).save(folder/'mine.png')
    def click(selector):page.locator(selector).first.click()
    click('#import');page.locator('#sheet').set_input_files(table)
    page.locator('#files').set_input_files(folder/'mine.png')
    click('#confirm');page.locator('#finish').wait_for()
    result=page.locator('#modal').inner_text()
    assert '新增 2 件商品' in result and '匹配 1 张图片' in result and '待补图 1 件' in result,result
    assert page.locator('#modal li').count()==3
    page.screenshot(path=qa/'errors.png')
    note('CSV import, 2 accepted, 1 unique PNG matched, 1 missing, 3 rejected incl duplicate SKU')
    click('#finish')
    assert page.locator('#list button[data-id]').count()==2
    click('#list .item:nth-child(2) button')
    click('[data-style=print]')
    page.locator('[data-key=price]').fill('€ 19.99')
    until(page,"document.querySelector('#saveState').innerText.includes('已保存')")
    page.reload()
    page.locator('#list .selected').wait_for()
    assert page.locator('[data-key=price]').input_value()=='€ 19.99'
    assert page.locator('[data-style=print]').get_attribute('aria-pressed')=='true'
    note('Price and template persisted across refresh')
    click('[data-style=film]');click('#approve')
    page.locator('#approve.approved').wait_for()
    # A clean installation loads Kokoro and synthesizes the first track on demand.
    until(page,"document.querySelector('#duration').innerText!=='--:--'",timeout=105000)
    click('#play');until(page,"document.querySelector('#sound').currentTime > .35")
    click('#play');click('#next');click('#mute');assert page.locator('audio').evaluate('a=>a.muted')
    note('Review, preview, seek and mute')
    click('#all');click('#batch');click('#confirm')
    page.locator('[data-fix]').wait_for()
    page.screenshot(path=qa/'isolated-failure.png')
    note('Missing image job failed in real queue')
    click('[data-fix]');page.locator('#imagefile').set_input_files(SAMPLES/'VF02.jpg')
    until(page,"document.querySelector('#toast').innerText.includes('已更新')")
    click('#jobs');click('[data-retry]')
    until(page,"document.querySelectorAll('.job .state.ok').length===2",timeout=160000)
    page.screenshot(path=qa/'retry-ok.png')
    note('Both jobs succeeded after single-item repair and retry')
    with page.expect_download() as dl:click('.job a[download]')
    dl.value.save_as(folder/'download.mp4')
    with page.expect_download() as dl:click('.batchtitle a')
    dl.value.save_as(folder/'batch.zip')
    with zipfile.ZipFile(folder/'batch.zip') as z:
        assert len(z.namelist())==4 and not z.testzip()
    subprocess.run([binary('ffmpeg'),'-v','error','-xerror','-threads','2','-i',str(folder/'download.mp4'),'-f','null','-'],check=True)
    note('MP4 download fully decoded and ZIP verified (2 MP4, 2 SRT)')
    click('[data-video]');until(page,"document.querySelector('video').currentTime>.2")
    click('#close')
    page.set_viewport_size({'width':390,'height':844})
    page.locator('[data-key=price]').fill('$ 88')
    until(page,"document.querySelector('#saveState').innerText.includes('已保存')")
    click('#delete');click('#confirm');until(page,"document.querySelectorAll('#list button[data-id]').length===1")
    click('#scope');until(page,"document.querySelectorAll('#list button[data-id]').length===10")
    assert page.evaluate("document.documentElement.scrollWidth===390")
    page.keyboard.press('Tab')
    assert page.evaluate("document.activeElement.tagName!=='BODY'")
    assert not errors,errors
    note('Mobile edit/delete, independent demo scope, keyboard focus, 390px viewport, zero page errors')
