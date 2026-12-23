from render import *
from products import examples
from PIL import Image
import io
sheet=Image.new('RGB',(1200,854))
with browser() as b:
    pg=b.new_page()
    for j,p in enumerate(examples()):
        meta=track(p)
        compose(pg,p,meta)
        raw=base64.b64decode(pg.evaluate('t=>frame(t)',meta['duration']*.117))
        im=Image.open(io.BytesIO(raw));im.thumbnail((240,427))
        sheet.paste(im,((j%5)*240,j//5*427))
sheet.save(ROOT/'qa/posters.jpg',quality=95)
