import json, os, re, unicodedata
from PIL import Image, ImageChops
R=json.load(open("_work/images_raw.json",encoding="utf-8"))
def slug(s):
    s=unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+","-",s).strip("-")
out={}
for r in R:
    im=Image.open(r["file"]).convert("RGBA")
    if not r["alpha"]:
        g=im.convert("L"); a=g.point(lambda v:255-v)       # ink darkness -> alpha
        im=Image.merge("RGBA",(Image.new("L",im.size,0),)*3+(a,))
    else:
        # ensure ink is black where alpha exists
        pass
    bbox=im.getchannel("A").point(lambda v:255 if v>12 else 0).getbbox()
    if bbox: im=im.crop(bbox)
    S=512; pad=16; im.thumbnail((S-2*pad,S-2*pad),Image.LANCZOS)
    canvas=Image.new("RGBA",(S,S),(0,0,0,0)); canvas.paste(im,((S-im.width)//2,(S-im.height)//2),im)
    fn=f'assets/monsters/{slug(r["monster"])}.webp'
    canvas.save(fn,"WEBP",quality=90,method=6); out[r["monster"]]=fn
json.dump(out,open("_work/images_final.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(len(out),sum(os.path.getsize(f) for f in out.values())//1024,"KB")