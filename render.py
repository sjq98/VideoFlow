"""One isolated, local Chrome canvas per job. Stream frames directly to FFmpeg."""
import base64,subprocess,os,time,json,re,shutil,contextlib
from media import ROOT,DATA,CACHE,track,srt
from products import image_path
from playwright.sync_api import sync_playwright
TEMP=DATA/'temp'
TEMP.mkdir(exist_ok=True)
EXPORTS=DATA/'exports'
EXPORTS.mkdir(exist_ok=True)
def binary(name):
    local=ROOT/'bin'/(name+'.exe')
    path=local if local.exists() else shutil.which(name)
    if not path:raise ValueError(f'找不到 {name}，请安装 FFmpeg 或放入 bin')
    return str(path)

def browser_env():
    return {**{k:v for k,v in os.environ.items() if not k.startswith('VF_LLM')},'TMP':str(TEMP),'TEMP':str(TEMP)}
@contextlib.contextmanager
def browser():
    with sync_playwright() as pw:
        opts=dict(headless=True,env=browser_env(),args=['--disable-background-networking','--disable-extensions'])
        if path:=os.getenv('VF_CHROME'):opts.update(executable_path=path)
        else:opts.update(channel='chrome')
        chrome=pw.chromium.launch(**opts)
        try:yield chrome
        finally:chrome.close()

def compose(page,p,meta):
    if not p.get('image') or not image_path(p['image']).is_file():raise ValueError('商品图缺失，请先上传图片再重试')
    urls=['data:image/'+('png' if p[k].endswith('.png') else 'jpeg')+';base64,'+base64.b64encode(image_path(p[k]).read_bytes()).decode() for k in ('image','detail') if p.get(k) and image_path(p[k]).exists()]
    page.goto((ROOT/'static/render.html').as_uri())
    page.evaluate("""async ([p,meta,urls])=>{
      const pics=await VF.assets(urls)
      const node=document.querySelector('canvas')
      window.frame=(t,quality=.933)=>{
        VF.draw(node,p,pics,meta,t)
        return node.toDataURL('image/jpeg',quality).split(',')[1]
      }
    }""",[p,meta,urls])

def encode(p,jid,report):
    started=time.monotonic()
    if not p.get('image') or not image_path(p['image']).is_file():raise ValueError('缺少商品图，请上传后重试')
    report(2,'合成语音')
    meta=track(p);frames=round(meta['duration']*24)
    report(9,'准备画面')
    stem=f"{p['sku']}_{p['lang']}_{p['style']}_{jid[:10]}"
    temp=TEMP/(jid+'.mp4');out=EXPORTS/(stem+'.mp4')
    cmd=[binary('ffmpeg'),'-y','-v','error','-threads','2','-f','image2pipe','-framerate','24','-vcodec','mjpeg','-i','-','-i',str(CACHE/(meta['key']+'.wav')),'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-filter_threads','2','-c:v','libx264','-threads','3','-preset','veryfast','-crf','17','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','-c:a','aac','-b:a','128k','-ar','48000',str(temp)]
    try:
        with browser() as b:
            page=b.new_page();compose(page,p,meta)
            with subprocess.Popen(cmd,env=browser_env(),stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) as ff:
                for i in range(0,frames,4):
                    images=page.evaluate('([i,end])=>Array.from({length:end-i},(_,j)=>window.frame((i+j)/24))',[i,min(i+4,frames)])
                    for im in images:ff.stdin.write(base64.b64decode(im))
                    if not i%12:report(10+int(86*i/frames),'合成画面')
                ff.stdin.close()
                if ff.wait(timeout=90):raise ValueError('FFmpeg 编码失败，请检查磁盘空间')
        report(98,'封装字幕')
        out.with_suffix('.srt').write_text(srt(meta),'utf-8-sig')
        manifest=dict(id=jid,product=p,timeline=meta,frames=frames,fps=24,render_seconds=round(time.monotonic()-started,3))
        out.with_suffix('.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),'utf8')
        temp.replace(out)
    finally:temp.unlink(missing_ok=True)
    return out.name

if __name__=='__main__':
    from products import examples
    with browser() as b:
        page=b.new_page()
        for p in examples()[:3]:
            meta=track(p);compose(page,p,meta)
            for i,v in enumerate([.065,.4,.642,.962]):
                (ROOT/'qa'/f"{p['sku']}-{i}.jpg").write_bytes(base64.b64decode(page.evaluate('t=>frame(t)',meta['duration']*v)))
