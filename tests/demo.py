"""Record actual actions, retaining the uncut browser capture and timing marks."""
from pathlib import Path
import sys,math,zipfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import *
with isolated(17823) as (folder,url),browser() as b:
    book=load_workbook(SAMPLES/'catalog.xlsx');sheet=book.active
    sheet.delete_rows(5,7);sheet['D2']='¥ 9.90';sheet['F2']='print'
    sheetfile=qa/'studio-collection.xlsx';book.save(sheetfile)
    ctx=b.new_context(viewport={'width':1440,'height':900},record_video_dir=folder,record_video_size={'width':1440,'height':900})
    page=ctx.new_page();record=page.video
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    zero=time.monotonic()
    page.goto(url)
    page.locator('#list button[data-id]').first.wait_for()
    page.wait_for_timeout(700)
    # A pointer and click ring are the only recording overlay in the browser.
    page.evaluate("""()=>{
        const m=document.createElement('div')
        m.style.cssText='position:fixed;top:0;left:0;width:29px;height:29px;transform:translate(790px,450px);pointer-events:none;z-index:9999;filter:drop-shadow(0 3px 3px #0005)'
        m.innerHTML='<svg viewBox="0 0 32 32" style="width:29px;height:29px"><path fill="#232133" stroke="white" stroke-width="2" d="M2 2L5 26L11 19L18 30L23 27L16 16L26 15Z"/></svg>'
        document.body.append(m)
        const mount=()=>{const d=document.querySelector('dialog[open]')||document.body;if(m.parentElement!==d)d.appendChild(m)}
        new MutationObserver(mount).observe(document.querySelector('dialog'),{attributes:true,attributeFilter:['open']})
        document.addEventListener('mousemove',e=>{m.style.transform='translate('+e.clientX+'px,'+e.clientY+'px)'})
        document.addEventListener('pointerdown',e=>{
          const r=document.createElement('div')
          r.style.cssText='position:absolute;left:-24px;top:-24px;border:4px solid #754ff5;background:#725bfe33;border-radius:50%;width:50px;height:50px'
          m.append(r);r.animate([{transform:'scale(.1)',opacity:1},{transform:'scale(1.6)',opacity:0}],430).onfinish=()=>r.remove()
        })
    }""")
    marks={};xy=[790,450]
    def mark(key):
        marks[key]=round(time.monotonic()-zero,3);print(key,marks[key],flush=True)
    def wait(seconds):page.wait_for_timeout(round(1000*seconds))
    def move(selector):
        box=page.locator(selector).first.bounding_box()
        x=box['x']+box['width']*.53;y=box['y']+box['height']*.49
        for j in range(16):
            k=(1-math.cos((j+1)/16*math.pi))*.5
            page.mouse.move(xy[0]+(x-xy[0])*k,xy[1]+(y-xy[1])*k)
            page.wait_for_timeout(15)
        xy[:]=[x,y];wait(.13)
    def click(selector):
        move(selector);page.mouse.click(*xy);wait(.43)
    mark('import')
    click('#import');move('#sheet');page.locator('#sheet').set_input_files(sheetfile);wait(.68)
    move('#files');page.locator('#files').set_input_files([SAMPLES/f'VF0{i}.jpg' for i in range(1,4)]);wait(.72)
    click('#confirm');page.locator('#finish').wait_for();wait(.72)
    assert '匹配 3 张图片' in page.locator('#modal').inner_text()
    click('#finish');mark('edit')
    click('[data-key="price"]');page.keyboard.press('Control+a');page.keyboard.type('12.90',delay=83)
    page.locator('[data-key=price]').fill('¥ 12.90');wait(.86)
    click('[data-style=beat]');wait(.81);click('[data-style=film]');wait(.97)
    mark('voice')
    move('textarea');wait(.49);move('#listen');wait(.45);click('#play')
    until(page,"document.querySelector('#sound').currentTime>.15",timeout=15000)
    wait(3.14);click('#play')
    click('#approve');mark('export')
    wait(.68);click('#batch');wait(1.65)
    with page.expect_response('**/api/export') as event:click('#confirm')
    job=event.value.json()
    assert job['count']==3
    wait(1.74);mark('render')
    until(page,"document.querySelectorAll('.job .state.ok').length===3",timeout=170000)
    mark('download');wait(.92)
    with page.expect_download() as event:click('.batchtitle a')
    out=folder/'download.zip';event.value.save_as(out)
    with zipfile.ZipFile(out) as z:
        files=z.namelist();assert len(files)==6 and z.testzip() is None
    wait(.65);click('[data-video]');wait(3.5);mark('end')
    page.screenshot(path=qa/'demo-video.png')
    ctx.close()
    record.save_as(qa/'workbench.webm')
    assert not errors,errors
    (qa/'demo.json').write_text(json.dumps(dict(marks=marks,download=files,errors=errors),indent=2),'utf8')
