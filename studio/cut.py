"""Cut the actual Playwright capture into chapters and append three real deliverables."""
from render import ROOT,binary
from media import np,bed,wave,RATE
from PIL import Image,ImageDraw,ImageFont
import json,subprocess,math
qa=ROOT/'qa';out=ROOT/'output';ed=qa/'edit';ed.mkdir(exist_ok=True)
def cmd(args):
    subprocess.run([binary('ffmpeg'),'-loglevel','error','-y','-threads','2','-filter_threads','2','-filter_complex_threads','2',*map(str,args)],check=True)
def f(size,face='msyhbd.ttc'):
    return ImageFont.truetype('C:/Windows/Fonts/'+face,size)
chapters=[
('导入商品','选择表格与图片','自动匹配 SKU'),
('编辑画面','核对价格与品牌','切换三套模板'),
('试听配音','中英神经语音','按句匹配字幕'),
('批量导出','确认商品与版本','提交本地队列'),
('查看成片','等待片段已加速','下载视频与字幕')]
fg='#fafaff';muted='#b4b4cb';accent='#ac9aff';dark='#171722'
def skin(i):
    image=Image.new('RGB',(1920,1080),dark)
    d=ImageDraw.Draw(image)
    x=54
    for n,l in enumerate([[0,0,18,0,39,39,20,39],[24,0,37,0,45,14,36,30],[50,0,63,0,42,40,28,40]]):
        d.polygon([(x+px,72+py) for px,py in zip(l[::2],l[1::2])],['#725aff','#9e8cff','#8b72ff'][n])
    d.text((x+78,69),'VideoFlow',font=f(42,'arialbd.ttf'),fill=fg)
    if i<5:
        d.line((x,184,342,184),fill='#474557',width=2)
        d.text((x,329),f'0{i+1}   /   05',font=f(28,'consolab.ttf'),fill=accent)
        d.text((x,406),chapters[i][0],font=f(62),fill=fg)
        for j,s in enumerate(chapters[i][1:]):d.text((x,530+54*j),s,font=f(32,'msyh.ttc'),fill=muted)
        d.text((x,942),'LOCAL  STUDIO',font=f(24,'consolab.ttf'),fill=accent)
        for j in range(5):d.rectangle((x+57*j,997,x+57*j+45,1003),fill=accent if j<=i else '#423c57')
        d.rounded_rectangle((387,67,1866,1013),radius=19,fill='#333343')
        d.ellipse((399,81,405,87),fill=accent)
    else:
        d.text((1850,83),'1080 × 1920     /     MP4     /     24 FPS',font=f(28,'consolab.ttf'),fill=accent,anchor='ra')
        for j,style in enumerate(['光影大片','杂志留白','律动快切']):
            d.text((364+596*j,1001),style,font=f(30),fill=fg,anchor='mm')
    image.save(ed/f'{i}.png')
for i in range(6):skin(i)
markers=json.loads((qa/'demo.json').read_text('utf8'))['marks']
footage=qa/'workbench.webm'
real=float(subprocess.check_output([binary('ffprobe'),'-v','error','-show_entries','format=duration','-of','csv=p=0',footage]))
print('capture',real,markers,flush=True)
offset=real-markers['end']
# VideoCapture starts before page.goto. Correct a small clock origin difference.
# The video clock may drift slightly under CPU load. Keep the complete final playback.
markers['import']=max(.55,markers['import']-.45)
if 2<offset<8:
    markers['export']+=offset*.8
    markers['render']+=offset*.9
    markers['download']+=offset*.85
markers['end']=real-.06
steps=['import','edit','voice','export','render','download','end']
lengths=[7,6.5,7,6,3,6]
stamps=np.cumsum([0]+lengths).tolist()
rail=bed(int(RATE*sum(lengths)),'film')*.15
for i,sec in enumerate(stamps[:5]):
    v=np.load(qa/f'voice{i}.npy')
    k=round((sec+.5)*RATE)
    rail[k:k+len(v)]+=v*.91
with wave.open(str(ed/'voice.wav'),'wb') as r:
    r.setparams((1,2,RATE,len(rail),'NONE',''))
    r.writeframes((rail.clip(-.94,.94)*32767).astype('<i2').tobytes())
vopts=['-c:v','libx264','-threads','3','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-r','24','-an']
for j,length in enumerate(lengths):
    t0=markers[steps[j]];t1=markers[steps[j+1]]
    print(j,t0,t1,length,flush=True)
    target=ed/f'chapter{j}.mp4'
    graph=f'[0:v]setpts=(PTS-STARTPTS)*{length/(t1-t0):.8f},fps=24,tpad=stop_mode=clone:stop_duration=1[ui];[1:v][ui]overlay=407:90:shortest=1,drawbox=0:1074:1920:6:color=0x323143:t=fill,scale=out_color_matrix=bt709[out]'
    cmd(['-ss',t0,'-t',t1-t0,'-i',footage,'-loop','1','-framerate','24','-i',ed/f'{min(4,j)}.png','-filter_complex',graph,'-map','[out]','-frames:v',round(length*24),*vopts,target])
playlist=ed/'list.txt'
playlist.write_text('\n'.join(f"file 'chapter{j}.mp4'" for j in range(len(lengths))),'utf8')
cmd(['-f','concat','-safe','0','-i',playlist,'-c','copy',ed/'screen.mp4'])
jobs=json.loads((qa/'batch.json').read_text('utf8'))['jobs']
clips=[out/next(row['filename'] for row in jobs if row['sku']==f'VF0{j}') for j in (1,2,3)]
# Each reel plays at normal speed. Keep the first voice and its natural ending.
graph=(''.join(f'[{i+1}:v]scale=450:800[v{i}];' for i in range(3))+
       '[0:v][v0]overlay=139:151[m0];[m0][v1]overlay=735:151[m1];[m1][v2]overlay=1331:151[out]')
cmd(['-loop','1','-framerate','24','-i',ed/'5.png',*[a for file in clips for a in ['-threads','1','-i',file]],'-filter_complex',graph,'-map','[out]','-frames:v',332,*vopts,ed/'montage.mp4'])
playlist.write_text("file 'screen.mp4'\nfile 'montage.mp4'\n",'utf8')
cmd(['-f','concat','-safe','0','-i',playlist,'-i',ed/'voice.wav','-i',clips[0],'-filter_complex','[1:a]aresample=48000[vo];[2:a]aresample=48000[orig];[vo][orig]concat=n=2:v=0:a=1[a]','-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','160k','-movflags','+faststart',out/'VideoFlow-demo.mp4'])
