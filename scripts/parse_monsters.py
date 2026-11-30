import json,re,sys
sys.stdout.reconfigure(encoding="utf-8")
SHY="\u00ad"
ACCENTS={"ANGEL":"\u00c1NGEL","EXTRANO":"EXTRA\u00d1O","MOLE FASICA":"MOLE F\u00c1SICA","ARBOL DE LA MUERTE":"\u00c1RBOL DE LA MUERTE","TENTACULO":"TENT\u00c1CULO","NUCLEO BIONICO":"N\u00daCLEO BI\u00d3NICO","ESPANTAPAJAROS":"ESPANTAP\u00c1JAROS","SERAFIN":"SERAF\u00cdN","AZOTE SOMBRIO":"AZOTE SOMBR\u00cdO","CANGREJO CARRONERO":"CANGREJO CARRO\u00d1ERO"}
def nice(n):
    n=n.strip(); n=ACCENTS.get(n,n); return n[:1]+n[1:].lower()
def join(parts):
    s=""
    for t in parts:
        t=t.rstrip("\t ").replace("\t"," ")
        if s.endswith(SHY): s=s[:-1]+t.lstrip()
        else: s=(s+" "+t).strip() if s else t.strip()
    return s.replace(SHY,"")
def load(): return json.load(open("_work/monsters_lines.json",encoding="utf-8"))
def parse():
    L=load(); mons=[]; cur=None
    for l in L:
        sp=l["spans"]; f=sp[0][0]; txt="".join(s[2] for s in sp)
        if f.startswith(("nusaliver","CCSign")) and sp[0][1]>=14.2 and len(txt.strip())>2:
            cur={"name":nice(txt),"page":l["p"],"hearts_raw":"","stats":[],"actions":[],"flavor":[]}; mons.append(cur); continue
        if cur is None: continue
        if f.startswith("Higumin"): cur["hearts_raw"]=txt.strip(); continue
        if f in ("Calibri-Bold","Calibri-BoldItalic") and len(sp)==1 and not cur["actions"]:
            cur["stats"].append(txt.strip()); continue
        if f=="Calibri-Italic": cur["flavor"].append(txt); continue
        if f=="Calibri-Bold" and len(sp)>1:
            rest="".join(s[2] for s in sp[1:]).lstrip(": ")
            cur["actions"].append({"name":sp[0][2].strip(),"parts":[rest]}); continue
        if f=="Calibri" or f.startswith("Calibri-"):
            if cur["flavor"] or not cur["actions"]: cur["flavor"].append(txt)
            else: cur["actions"][-1]["parts"].append(txt)
    for m in mons:
        m["flavor_text"]=join(m["flavor"]); del m["flavor"]
        for a in m["actions"]: a["description"]=join(a["parts"]); del a["parts"]
    return mons

if __name__=="__main__":
    M=parse(); json.dump(M,open("_work/monsters_parsed.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print(len(M))
    for m in M: print(m["page"],m["name"],"|",m["hearts_raw"],"|",m["stats"],"|",len(m["actions"]),"| flavor",len(m["flavor_text"]))
