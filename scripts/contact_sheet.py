import json
from PIL import Image, ImageDraw
R=json.load(open("_work/images_raw.json",encoding="utf-8"))
print("unique monsters",len({r["monster"] for r in R}))
T=150; cols=8; rows=(len(R)+cols-1)//cols
sheet=Image.new("RGB",(cols*T,rows*(T+16)),(120,120,160)); dr=ImageDraw.Draw(sheet)
for i,r in enumerate(R):
    im=Image.open(r["file"]).convert("RGBA"); im.thumbnail((T-6,T-6))
    x,y=(i%cols)*T,(i//cols)*(T+16)
    sheet.paste(im,(x+3,y+3),im); dr.text((x+3,y+T),f'{r["monster"][:22]}{"" if r["alpha"] else " *"}',fill=(255,255,0))
sheet.save("_work/contact.png")