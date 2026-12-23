"""Disposable loopback service for the browser tests. No user profiles or external APIs."""
from pathlib import Path
from render import *
import tempfile,sys,urllib.request,uuid
from openpyxl import load_workbook
from products import SAMPLES
qa=ROOT/'qa'
@contextlib.contextmanager
def isolated(port=17823):
    (ROOT/'tmp').mkdir(exist_ok=True)
    qa.mkdir(exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix='lab-',dir=ROOT/'tmp'))
    url=f'http://127.0.0.1:{port}'
    (folder/'cache').mkdir()
    for file in CACHE.iterdir():
        if file.suffix in ('.wav','.json','.npy'):shutil.copyfile(file,folder/'cache'/file.name)
    env=dict(browser_env(),VF_PORT=str(port),VF_DATA=str(folder))
    with (folder/'service.log').open('wb') as stream:
        proc=subprocess.Popen([sys.executable,str(ROOT/'app.py')],env=env,stdout=stream,stderr=stream,cwd=ROOT)
        try:
            for i in range(50):
                if proc.poll()!=None:raise RuntimeError('Local service did not start')
                try:
                    time.sleep(.3)
                    resp=urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url+'/api/state',timeout=1)
                    if resp.getcode()==200:break
                except OSError:pass
            else:raise RuntimeError('server timeout')
            print('lab',folder.name,flush=True)
            yield folder,url
        finally:
            proc.terminate();proc.wait(timeout=10)

def until(page,expression,timeout=12000):
    deadline=time.monotonic()+timeout/1000
    while time.monotonic()<deadline:
        if page.evaluate(expression):return
        page.wait_for_timeout(220)
    page.screenshot(path=qa/'workflow-error.png')
    raise AssertionError('Timed out: '+expression)
