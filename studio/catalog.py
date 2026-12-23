"""Build editable product examples, plus the blank import workbook."""
import sys,json,csv
from pathlib import Path
sys.path.insert(0,'vendor')
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill
rows=[
('SUNDA','血橙气泡水','¥ 12.90','zh','film','红橙果香 · 330 mL','拉开拉环，听见夏天。\n细密气泡，带出明亮的血橙果香。\n加几块冰，配一片鲜橙。\n把午后的清爽，装进这一罐。'),
('MAISON RUE','Ambre No. 04','€ 69','en','print','Amber & cedar · 50 mL','What does golden hour smell like?\nWarm amber, with a touch of cedar.\nOne spray on your scarf before you leave.\nA hint of sunset, all evening long.'),
('VELA','复古胶片相机','¥ 429','zh','beat','轻巧机身 · 35 mm','先别急着看屏幕。\n把眼睛贴近取景框，对准那一抹蓝。\n按下橙色快门。\n等胶片洗出来，再收一次惊喜。'),
('MORI','Dome Lamp','$ 89','en','print','Moss green · Warm light','Turn the page, then turn down the lights.\nA soft glow falls across your book.\nThe green dome keeps the bulb out of sight.\nStay up for one more chapter.'),
('TONAL','无线蓝牙音箱','¥ 599','zh','beat','织物网罩 · 旋钮调音','给今晚的晚餐，挑一张唱片。\n转动金色旋钮，让音量刚刚好。\n蓝牙连接，少一根线。\n餐桌旁，也能有现场感。'),
('LUNEA','Hydra Serum','$ 32','en','film','Dropper bottle · 30 mL','Keep your morning routine simple.\nUse the dropper to measure a few drops.\nPat gently onto damp skin.\nFollow with your favorite moisturizer.'),
('MELLO','日光陶瓷杯','¥ 86','zh','film','手感釉面 · 320 mL','清晨第一杯，给自己多留点时间。\n圆润的杯口，宽宽的把手。\n倒入刚冲好的咖啡。\n把这一抹暖黄，捧在手心。'),
('AOMI','Uji Matcha','£ 24','en','print','Stone milled · 80 g','Your afternoon matcha starts here.\nSift a spoonful into a warm bowl.\nAdd water and whisk in a zigzag.\nWatch a fine layer of foam appear.'),
('TICK','暮紫桌面钟','¥ 159','zh','beat','奶油白表盘 · 静音机芯','抬起头，就能看见时间。\n浅紫外壳，衬着奶油白表盘。\n一根橘红色秒针，轻轻走过。\n让手机离书桌远一点。'),
('FEU','Cedar Candle','$ 38','en','film','Cedarwood · 220 g','Set the table for a quiet evening.\nLight the wick and watch the amber glass glow.\nCedar fills the room.\nTake a moment before dinner begins.')]
items=[]
for i,(brand,name,price,lang,style,feature,copy) in enumerate(rows,1):
    code='VF%02d'%i
    items.append(dict(sku=code,brand=brand,name=name,price=price,lang=lang,style=style,feature=feature,copy=copy,image=code+'.jpg',detail=code+'-detail.jpg',voice=3 if i%3 else 2,volume=85,music=18,source='人工',approved=False))
Path('samples/catalog.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),'utf8')
keys='sku brand name price lang style feature copy image'.split()
for filename,entries in [('catalog',items),('template',[])]:
    book=Workbook();sheet=book.active;sheet.title='Products';sheet.append(keys)
    with open('samples/'+filename+'.csv','w',newline='',encoding='utf-8-sig') as f:
        out=csv.writer(f);out.writerow(keys)
        for row in entries:
            fields=[row[k] for k in keys];sheet.append(fields);out.writerow(fields)
    for c in sheet[1]:
        c.fill=PatternFill('solid',fgColor='4947D5');c.font=Font(bold=True,color='FFFFFF')
        sheet.column_dimensions[c.column_letter].width=44 if c.value=='copy' else 21
    sheet.freeze_panes='A2';book.save('samples/'+filename+'.xlsx')
