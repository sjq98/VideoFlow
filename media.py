"""Local bilingual narration, timing and original instrumental beds."""
import sys,os,hashlib,threading,json,wave,re,math
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'vendor'))
import numpy as np
MODELS=Path(os.environ.get('VF_MODELS',ROOT/'models')).resolve()
DATA=Path(os.environ.get('VF_DATA',ROOT/'data')).resolve()
CACHE=DATA/'cache'
CACHE.mkdir(parents=True,exist_ok=True)
RATE=24000
lock=threading.Lock()
engines={}

def engine(lang):
    import sherpa_onnx as so
    d=MODELS/('kokoro-int8-multi-lang-v1_1' if lang=='zh' else 'kokoro-en-v0_19')
    def file(name):return str(d/name)
    opts=dict(model=file('model.int8.onnx' if lang=='zh' else 'model.onnx'),tokens=file('tokens.txt'),voices=file('voices.bin'),data_dir=file('espeak-ng-data'))
    if lang=='zh':opts.update(lexicon=file('lexicon-us-en.txt')+','+file('lexicon-zh.txt'))
    if not Path(opts['model']).is_file():raise ValueError('未找到 Kokoro 模型，请检查 VF_MODELS 和 README')
    model=so.OfflineTtsModelConfig(num_threads=2)
    model.kokoro=so.OfflineTtsKokoroModelConfig(**opts)
    config=so.OfflineTtsConfig(model=model)
    if not config.validate():raise ValueError('请检查 Kokoro 模型文件')
    return so.OfflineTts(config)

def phrases(text,lang):
    limit=24 if lang=='zh' else 62
    result=[]
    for line in re.split(r'\n+|(?<=[。！？!?])|(?<=\.)\s+',text.strip()):
        line=line.strip()
        while len(line)>limit:
            cuts=[m.end() for m in re.finditer(r'[\s,;，；、]',line[:limit])]
            n=cuts[-1] if cuts and cuts[-1]>=limit*.4 else limit
            result.append(line[:n].strip())
            line=line[n:].strip()
        if line:result.append(line)
    return [line for line in result if re.search(r'\w',line)]

def digest(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()[:32]

def speak(line,lang,sid):
    name=CACHE/(digest(['speech2',lang,sid,line])+'.npy')
    if name.exists():return np.load(name,allow_pickle=False)
    if lang not in engines:engines[lang]=engine(lang)
    spoken=line
    for symbol,word in zip('$¥€£',['美元','人民币','欧元','英镑'] if lang=='zh' else [' dollars',' yuan',' euros',' pounds']):
        spoken=re.sub(re.escape(symbol)+r'\s*(\d+(?:\.\d+)?)',lambda m:m[1]+word,spoken)
    out=engines[lang].generate(spoken,sid=sid,speed=1.01 if lang=='zh' else .996)
    if out.sample_rate!=RATE:raise ValueError('模型采样率需要 24 kHz')
    v=np.asarray(out.samples,dtype=np.float32)
    nz=np.flatnonzero(abs(v)>.004)
    if not len(nz):raise ValueError('未能读出文案，请核对语言与文字')
    v=v[max(0,nz[0]-1200):nz[-1]+2160]
    v=np.tanh(v*.144/max(.004,np.sqrt(np.mean(v**2))))
    np.save(name,v);return v

def bed(n,style):
    # A repeating four-bar motif with a long, soft release and a quiet pulse.
    audio=np.zeros(n,dtype=np.float32)
    scale,tempo={'film':([62,69,73,76,71,64,69,66],96),'print':([60,67,71,74,67,64,69,71],80),'beat':([57,64,69,72,67,64,60,64],117)}[style]
    def note(at,hz,duration,amp,perc=False):
        start=int(at*RATE);length=min(n-start,int(RATE*duration))
        if length<=0:return
        t=np.arange(length)/RATE
        phase=2*math.pi*t*hz
        sound=np.sin(phase+(14*(1-np.exp(-50*t)) if perc else 0))+.21*np.sin(phase*2.002)
        audio[start:start+length]+=amp*sound*np.exp(-5*t/duration)*np.minimum(1,t*(600 if perc else 65))
    delta=60/tempo
    for i in range(math.ceil(n/RATE/delta)):
        off=[0,-3,-5,-2][i//4%4]
        note(i*delta,440*2**((scale[i%8]+off-69)/12),1.9,.24)
        if i%2==0:note(i*delta,110*2**((5+off)/12),2.1,.26)
        if style!='print':note(i*delta,67,.39,.27,True)
        if style=='beat':note((i+.5)*delta,850,.12,.087,True)
    return audio*np.minimum(1,np.arange(n)[::-1]/(RATE*.64))

def track(p):
    key=digest(['mix4']+[p[k] for k in ('copy','lang','voice','volume','style','music')])
    manifest=CACHE/(key+'.json')
    with lock:
        if manifest.exists() and manifest.with_suffix('.wav').exists():
            return json.loads(manifest.read_text('utf8'))
        lines=phrases(p['copy'],p['lang'])
        if not lines:raise ValueError('请填写可朗读的口播文案')
        cues=[];cursor=int(.56*RATE);fragments=[]
        for line in lines:
            v=speak(line,p['lang'],p['voice'])
            cues.append(dict(text=line,start=cursor/RATE,end=(cursor+len(v))/RATE))
            fragments.append((cursor,v));cursor+=len(v)+int(.18*RATE)
        duration=max(10.5,math.ceil((cursor/RATE+1.26)*24)/24)
        n=round(duration*RATE)
        audio=np.zeros(n,dtype=np.float32)
        for pos,v in fragments:audio[pos:pos+len(v)]=v*p['volume']/100
        audio+=bed(n,p['style'])*p['music']/100
        levels=[round(float(np.percentile(abs(a),95)),3) for a in np.array_split(audio,128)]
        with wave.open(str(manifest.with_suffix('.wav')),'wb') as f:
            f.setparams((1,2,RATE,n,'NONE',''));f.writeframes((np.clip(audio,-.965,.965)*32767).astype('<i2').tobytes())
        result=dict(key=key,duration=duration,cues=cues,levels=levels)
        manifest.write_text(json.dumps(result,ensure_ascii=False),'utf8')
        return result

def srt(meta):
    def stamp(x):
        seconds,ms=divmod(round(x*1000),1000)
        minutes,s=divmod(seconds,60)
        return f'{minutes//60:02}:{minutes%60:02}:{s:02},{ms:03}'
    return '\n\n'.join(f"{i}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}" for i,c in enumerate(meta['cues'],1))+'\n'
if __name__=='__main__':
    import time
    for product in json.loads((ROOT/'samples/catalog.json').read_text('utf8')):
        t=time.monotonic();meta=track(product);print(product['sku'],round(meta['duration'],2),meta['key'],round(time.monotonic()-t,2),flush=True)
