import pymupdf, json, os, sys
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
PDF=r"C:\Users\natot\Documents\Github\icrpg-es\_docs\PDF_ICRPG-Master-Edition_Spanish_3bRMefkD2giAO4f9.pdf"
OUT="_work/img_raw"; os.makedirs(OUT,exist_ok=True)
d=pymupdf.open(PDF); M=json.load(open("_work/monsters_parsed.json",encoding="utf-8"))
def get_rgba(xref,smask):
    pix=pymupdf.Pixmap(d,xref)
    if pix.colorspace and pix.colorspace.n not in (1,3): pix=pymupdf.Pixmap(pymupdf.csRGB,pix)
    if smask:
        m=pymupdf.Pixmap(d,smask)
        if (pix.width,pix.height)!=(m.width,m.height): m=pymupdf.Pixmap(m,pix.width,pix.height) if False else m
        try: pix=pymupdf.Pixmap(pix,m)
        except Exception as e: print("mask fail",xref,e)
    return pix
res=[]
pages=sorted({m["page"] for m in M})
# monster bands per page
for pn in pages:
    p=d[pn-1]; ms=[m for m in M if m["page"]==pn]
    ys=json.load(open("_work/monsters_lines.json",encoding="utf-8"))
    names=[l["y"] for l in ys if l["p"]==pn and l["spans"][0][0].startswith(("nusaliver","CCSign")) and l["spans"][0][1]>=14.2 and len("".join(s[2] for s in l["spans"]).strip())>2]
    cands=[]
    for im in p.get_images(full=True):
        xref,smask=im[0],im[1]
        for r in p.get_image_rects(xref):
            w,h=r.width,r.height
            if w>=100 and h>=100 and w<430:
                cands.append((xref,smask,r))
    seen=set()
    for (xref,smask,r) in cands:
        if (xref,round(r.y0)) in seen: continue
        seen.add((xref,round(r.y0)))
        cy=(r.y0+r.y1)/2
        idx=max([i for i,y in enumerate(names) if y-30<=cy] or [0])
        # assign to band by center
        band=0
        for i,y in enumerate(names):
            if cy>=y-20: band=i
        pix=get_rgba(xref,smask)
        fn=f"{OUT}/p{pn}_{xref}.png"; pix.save(fn)
        res.append({"page":pn,"xref":xref,"smask":smask,"rect":[round(v,1) for v in r],"band":band,"file":fn,"monster":ms[band]["name"] if band<len(ms) else None,"alpha":pix.alpha})
json.dump(res,open("_work/images_raw.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
for r in res: print(r["page"],r["xref"],r["rect"],r["alpha"],"->",r["monster"])
print(len(res))