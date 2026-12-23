"""Chinese voice-over for the screen recording. Run with the project runtime."""
from media import *
lines=[
'从商品表开始，一次导入三件商品和对应的图片。',
'核对图片和价格，再给商品切换一套画面模板。',
'字幕时长，跟着每一段配音自动变化。',
'确认预览效果，把三件商品一起加入导出队列。',
'等待过程已加速。成片和字幕可以整批下载。',
]
speech=[]
for i,line in enumerate(lines):
    v=speak(line,'zh',3)
    print(i,len(v)/RATE,flush=True)
    speech.append(v)
for i,v in enumerate(speech):np.save(ROOT/f'qa/voice{i}.npy',v)
