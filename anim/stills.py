import sys,base64,io
from playwright.sync_api import sync_playwright
from PIL import Image
page,out=sys.argv[1],sys.argv[2]; ts=[float(x) for x in sys.argv[3:]]
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':400,'height':400}); pg.on('pageerror',lambda e:print('ERR',e))
    pg.goto('file://'+page); ims=[]
    for t in ts:
        d=pg.evaluate(f'snap({t})'); ims.append(Image.open(io.BytesIO(base64.b64decode(d.split(',')[1]))).resize((432,768)))
    b.close()
n=min(5,len(ims)); r=(len(ims)+n-1)//n; g=Image.new('RGB',(432*n,768*r))
for i,im in enumerate(ims): g.paste(im,((i%n)*432,(i//n)*768))
g.save(out)
