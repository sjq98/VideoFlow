"""Exercise a real one-click ten-product run using the editor and queue UI."""
import time,datetime,json,shutil,os
from render import browser,ROOT,EXPORTS
url='http://127.0.0.1:'+os.getenv('VF_PORT','7821')
qa=ROOT/'qa'
start=time.monotonic()
data={'started':datetime.datetime.now().astimezone().isoformat()}
with browser() as b:
    page=b.new_page(viewport={'width':1440,'height':900})
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(url)
    page.locator('#import').click()
    page.locator('#examples').click()
    page.locator('#batchcount').get_by_text('10',exact=True).wait_for(timeout=10000)
    page.locator('#batch').click()
    page.screenshot(path=qa/'batch-confirm.png')
    with page.expect_response('**/api/export') as r:
        page.locator('#confirm').click()
    job=r.value.json()
    print(job,flush=True)
    assert job['count']==10
    data['batch']=job['batch']
    page.wait_for_timeout(2100)
    page.screenshot(path=qa/'batch-render.png')
    count=-1
    for _ in range(600):
        results=[j for j in page.request.get(url+'/api/jobs').json()['jobs'] if j['batch']==job['batch']]
        if len(results)==10:
            pending=sum(j['state'] in ['queued','running'] for j in results)
            if pending!=count:print(pending,'remaining',round(time.monotonic()-start,1),flush=True);count=pending
            if not pending:break
        page.wait_for_timeout(1800)
    data.update(elapsed_seconds=round(time.monotonic()-start,2),finished=datetime.datetime.now().astimezone().isoformat(),jobs=results,errors=errors)
    (qa/'batch.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),'utf8')
    page.wait_for_timeout(1600);page.screenshot(path=qa/'batch-done.png')
    assert len(results)==10 and all(j['state']=='done' for j in results) and not errors
    with page.expect_download() as received:page.locator('a[href="/zip/'+job['batch']+'"]').click()
    received.value.save_as(ROOT/'output/VideoFlow-10.zip')
    for j in results:
        for ext in ('.mp4','.srt','.json'):
            src=(EXPORTS/j['filename']).with_suffix(ext);shutil.copy2(src,ROOT/'output'/src.name)
    print('Complete',data['elapsed_seconds'])
