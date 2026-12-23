"""Probe, fully decode, compare the composited frames and measure audio timing."""
from render import *
import hashlib,datetime,zipfile,wave
from media import np, RATE,srt
from PIL import Image
import io
qa=ROOT/'qa';out=ROOT/'output'
start=time.monotonic()
def exec_media(name,args):return subprocess.check_output([binary(name),'-v','error']+[str(x) for x in args],stderr=subprocess.STDOUT)
def inspect(file,product):
    probe=json.loads(exec_media('ffprobe',['-show_streams','-show_format','-of','json',file]))
    video=next(r for r in probe['streams'] if r['codec_type']=='video')
    audio=next(r for r in probe['streams'] if r['codec_type']=='audio')
    length=float(probe['format']['duration'])
    assert video['codec_name']=='h264' and video['pix_fmt']=='yuv420p' and audio['codec_name']=='aac'
    assert (video['width'],video['height'])==((1080,1920) if product else (1920,1080))
    assert (10<=length<=20) if product else (35<=length<=60)
    assert not exec_media('ffmpeg',['-xerror','-threads',2,'-i',file,'-map','0:v','-map','0:a','-f','null','-'])
    pcm=np.frombuffer(exec_media('ffmpeg',['-i',file,'-vn','-f','f32le','-ar',RATE,'-ac',1,'-']),dtype='<f4')
    stats=dict(name=file.name,bytes=file.stat().st_size,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),duration=length,video=video['codec_name'],size=[video['width'],video['height']],pixel_format=video['pix_fmt'],fps=video['avg_frame_rate'],frames=int(video['nb_frames']),audio=audio['codec_name'],sample_rate=audio['sample_rate'],rms_db=round(float(20*np.log10(np.sqrt(np.mean(pcm**2)))),2),peak_db=round(float(20*np.log10(abs(pcm).max())),2),decode='passed')
    assert -35<stats['rms_db']<-8 and stats['peak_db']<0
    probe['format']['filename']=file.name
    return stats,pcm,probe

def test():
    batch=json.loads((qa/'batch.json').read_text('utf8'));report=[];raw={}
    with zipfile.ZipFile(out/'VideoFlow-10.zip') as z:
        assert len(z.namelist())==20 and z.testzip() is None
        for file in z.namelist():assert z.read(file)==(out/file).read_bytes()
    grid=Image.new('RGB',(216*8,384*5))
    with browser() as b:
        page=b.new_page()
        for idx,file in enumerate(sorted(out/j['filename'] for j in batch['jobs'])):
            stats,pcm,raw[file.name]=inspect(file,True)
            info=json.loads(file.with_suffix('.json').read_text('utf8'));meta=info['timeline'];p=info['product']
            assert info['frames']==stats['frames']
            assert file.with_suffix('.srt').read_text('utf-8-sig')==srt(meta)
            assert file.name in [x['filename'] for x in batch['jobs']]
            t=meta['duration']
            assert abs(stats['duration']-t)<.005
            stats.update(sku=p['sku'],template=p['style'],language=p['lang'],render_seconds=info['render_seconds'],tail_seconds=round(t-meta['cues'][-1]['end'],3))
            assert stats['tail_seconds']>.65
            with wave.open(str(CACHE/(meta['key']+'.wav')),'rb') as r:
                reference=np.frombuffer(r.readframes(r.getnframes()),dtype='<i2').astype(float)/32768
            alignment=[]
            for cue in meta['cues']:
                a,bx=[round(cue[k]*RATE) for k in ('start','end')]
                v=reference[a:bx];y=pcm[a:bx]
                corr=np.corrcoef(v,y)[0,1]
                assert corr>.95
                alignment.append(dict(text=cue['text'],start=round(a/RATE,4),end=round(bx/RATE,4),audio_correlation=round(float(corr),6),caption_first_frame_ms=round(math.ceil(a*24/RATE)*1000/24-a*1000/RATE,2)))
            stats['cues']=alignment
            compose(page,p,meta)
            comparisons=[]
            for n,ratio in enumerate([.088,.421,.665,.958]):
                k=round(ratio*t*24);pos=k/24
                frame=exec_media('ffmpeg',['-threads',2,'-ss',pos,'-i',file,'-frames:v',1,'-vf','scale=216:384','-f','image2pipe','-c:v','png','-'])
                decoded=Image.open(io.BytesIO(frame)).convert('RGB')
                grid.paste(decoded,((idx%2*4+n)*216,idx//2*384))
                live=Image.open(io.BytesIO(base64.b64decode(page.evaluate("t=>frame(t)",pos)))).resize((216,384))
                mae=float(np.abs(np.array(decoded,dtype=float)-np.array(live,dtype=float)).mean())
                comparisons.append(dict(frame=k,mean_abs_error=round(mae,3)))
                assert mae<7,(file,mae)
            stats['preview_comparison']=comparisons
            report.append(stats)
            print(stats['sku'],stats['duration'],stats['peak_db'],stats['rms_db'],stats['tail_seconds'],min(c['audio_correlation'] for c in alignment),flush=True)
    assert len(report)==10
    grid.save(qa/'contact.jpg',quality=95)
    if (out/'VideoFlow-demo.mp4').exists():
        file=out/'VideoFlow-demo.mp4';stats,pcm,raw[file.name]=inspect(file,False);report.append(stats)
    (qa/'probes.json').write_text(json.dumps(raw,indent=2),'utf8')
    (qa/'verified.json').write_text(json.dumps(dict(verified=datetime.datetime.now().astimezone().isoformat(),elapsed_seconds=round(time.monotonic()-start,2),batch=batch['batch'],zip='20 files verified byte-for-byte',results=report),indent=2,ensure_ascii=False),'utf8')
    print('verified',len(report),flush=True)
if __name__=='__main__':
    import math
    test()
