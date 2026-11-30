import pymupdf, json
PDF=r"C:\Users\natot\Documents\Github\icrpg-es\_docs\PDF_ICRPG-Master-Edition_Spanish_3bRMefkD2giAO4f9.pdf"
SECTIONS={"monsters":(128,151),"spells":(346,377),"tables":(380,407)}
def dump():
    d=pymupdf.open(PDF)
    for name,(a,b) in SECTIONS.items():
        out=[]
        for pn in range(a,b+1):
            p=d[pn-1]
            for blk in p.get_text("dict")["blocks"]:
                if blk["type"]!=0: continue
                for l in blk["lines"]:
                    spans=[[s["font"],round(s["size"],1),s["text"]] for s in l["spans"] if s["text"]]
                    if not "".join(s[2] for s in spans).strip(): continue
                    out.append({"p":pn,"x":round(l["bbox"][0],1),"y":round(l["bbox"][1],1),"x1":round(l["bbox"][2],1),"spans":spans})
        out.sort(key=lambda l:(l["p"],l["y"],l["x"]))
        json.dump(out,open(f"_work/{name}_lines.json","w",encoding="utf-8"),ensure_ascii=False)
        print(name,len(out))
if __name__=="__main__": dump()