"""Genera los documentos Actor (type='monster') en packs-src/monsters/ para Foundry VTT v13+ (icrpgme)."""
import hashlib
import json
import os
import re
import shutil
import sys
import unicodedata

sys.stdout.reconfigure(encoding="utf-8")

MODULE = "icrpg-es-compendium"
OUT_DIR = "packs-src/monsters"
ATTR = {
    "FUE": "strength",
    "DES": "dexterity",
    "CON": "constitution",
    "INT": "intelligence",
    "SAB": "wisdom",
    "CAR": "charisma",
}
NAME_FIX = {
    "Progenie de azatoth": "Progenie de Azatoth",
}


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def mkid(key: str) -> str:
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]


def sent(s: str) -> str:
    s = s.strip()
    if not s:
        return s
    res = s[:1].upper() + s[1:].lower()
    # Preservar siglas de características / términos clave
    for acro in ("FUE", "DES", "CON", "INT", "SAB", "CAR", "PG"):
        res = re.sub(rf"\b{acro.lower()}\b", acro, res)
    return res


def parse_stats(lines):
    sysd = {"attributes": {}, "efforts": {}, "allRollsMod": 0}
    extra = []
    txt = " ".join(lines)
    toks = [t.strip() for t in re.split(r",(?![^()]*\))", txt) if t.strip()]
    for t in toks:
        m = re.match(r"^([+-]\d+)\s+(.*)$", t)
        if not m:
            extra.append(sent(t))
            continue
        n = int(m.group(1))
        rest = m.group(2).strip()
        unit = ""
        if "/" in rest and not rest.startswith("ACC"):
            rest, unit = rest.split("/", 1)
            rest = rest.strip()
            unit = unit.strip()
        if rest == "TODAS LAS TIRADAS":
            sysd["allRollsMod"] = n
        elif rest == "CARACTERÍSTICAS":
            sysd["attributes"]["all"] = n
        elif rest == "ESFUERZO":
            sysd["efforts"]["all"] = n
        elif rest in ("ESFUERZO DE ARMA", "ARMA"):
            sysd["efforts"]["weapons"] = n
        elif rest == "ESFUERZO MÁGICO":
            sysd["efforts"]["energy"] = n
        elif rest == "ESFUERZO SUPREMO":
            sysd["efforts"]["ultimate"] = n
        elif rest in ATTR:
            sysd["attributes"][ATTR[rest]] = n
        elif rest == "TODO LO DEMÁS":
            sysd["_rest"] = n
        else:
            extra.append(sent(t))
            continue
        if unit:
            extra.append(f"{n:+d} {rest.lower()}/{unit.lower()}")

    # En icrpgme: mod = attribute + attributes.all + allRollsMod.
    # Si hay "+X TODO LO DEMÁS" (Agnar) o "+X TODAS LAS TIRADAS" junto con un atributo
    # específico (Azote sombrío: "+5 DES, +2 TODAS LAS TIRADAS"), el atributo específico
    # en el manual es el total deseado, así que almacenamos el delta sobre el bono global.
    if "_rest" in sysd:
        r = sysd.pop("_rest")
        for k, v in list(sysd["attributes"].items()):
            sysd["attributes"][k] = v - r
        sysd["allRollsMod"] = r
    elif sysd["allRollsMod"] != 0 and sysd["attributes"]:
        base_all = sysd["allRollsMod"]
        for k, v in list(sysd["attributes"].items()):
            if k != "all":
                sysd["attributes"][k] = v - base_all

    return sysd, extra


def main():
    monsters = json.load(open("_work/monsters_parsed.json", encoding="utf-8"))
    img_map = json.load(open("_work/images_final.json", encoding="utf-8"))

    if os.path.exists(OUT_DIR):
        shutil.rmtree(OUT_DIR)
    os.makedirs(OUT_DIR, exist_ok=True)

    id_map = {}
    docs = []
    for idx, m in enumerate(monsters):
        raw_name = m["name"]
        name = NAME_FIX.get(raw_name, raw_name)
        stats = list(m["stats"])
        actions = [dict(a) for a in m["actions"]]

        if name == "Primordial":
            actions[0]["name"] = stats.pop(1) + " " + actions[0]["name"]

        sysd, extra = parse_stats(stats)
        hearts_raw = m["hearts_raw"]
        hearts_count = hearts_raw.count("♥")
        extra_h = ""
        tail = re.sub(r"[♥\s]+", " ", hearts_raw).strip()
        if tail:
            extra_h = {"o 1 PG": "o 1 PG", "/BRAZO": "por brazo"}.get(tail, tail)
        if not hearts_raw:
            extra_h = {
                "Ángel": "Indestructible",
                "Demonio del polvo": "Variable según el tamaño",
                "Diablillos": "1 PG cada uno",
                "Núcleo biónico": "Indestructible",
                "Anillos": "Indestructible",
                "Enjambre": "1-4 corazones según el tamaño",
            }.get(name, "")

        # ICRPGMonsterDataModel limita hearts a max 10 (100 PG)
        if hearts_count > 10:
            extra_h = f"+{hearts_count - 10} ♥ ({hearts_count} corazones en total)"
            h = 10
        else:
            h = hearts_count

        system = {
            "description": m["flavor_text"],
            "attributes": {
                "all": 0,
                "strength": 0,
                "dexterity": 0,
                "constitution": 0,
                "intelligence": 0,
                "wisdom": 0,
                "charisma": 0,
                **sysd["attributes"],
            },
            "efforts": {
                "all": 0,
                "basic": 0,
                "weapons": 0,
                "guns": 0,
                "energy": 0,
                "ultimate": 0,
                **sysd["efforts"],
            },
            "allRollsMod": sysd["allRollsMod"],
            "health": {"hearts": h, "max": h * 10, "damage": 0, "value": h * 10},
            "extraAction": "; ".join(extra),
            "extraHealth": extra_h,
            "monsterActions": [
                {"name": sent(a["name"]), "description": a["description"]}
                for a in actions
            ],
            "sp": {"value": 0, "max": 10},
        }

        img_rel = img_map[raw_name]
        assert os.path.isfile(img_rel), f"Falta imagen: {img_rel}"
        img = f"modules/{MODULE}/{img_rel}"
        doc_id = mkid("monster:" + slug(name))
        id_map[name] = {"_id": doc_id, "img": img, "slug": slug(name)}

        doc = {
            "_id": doc_id,
            "_key": f"!actors!{doc_id}",
            "name": name,
            "type": "monster",
            "img": img,
            "system": system,
            "prototypeToken": {
                "name": name,
                "actorLink": False,
                "disposition": -1,
                "displayName": 20,
                "displayBars": 40,
                "bar1": {"attribute": "health"},
                "texture": {"src": img},
            },
            "items": [],
            "effects": [],
            "folder": None,
            "sort": (idx + 1) * 100000,
            "ownership": {"default": 0},
            "flags": {
                MODULE: {
                    "source": f"ICRPG Master Edition pág. {m['page'] - 8}",
                    "statsRaw": " / ".join(m["stats"]),
                    "heartsRaw": hearts_raw,
                }
            },
        }
        docs.append(doc)
        out_path = os.path.join(OUT_DIR, f"{slug(name)}.json")
        with open(out_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
            f.write("\n")

    with open("_work/monster_ids.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(id_map, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"Generados {len(docs)} monstruos en {OUT_DIR}")
    for d in docs:
        s = d["system"]
        a = {k: v for k, v in s["attributes"].items() if v}
        e = {k: v for k, v in s["efforts"].items() if v}
        print(
            f"  {d['name']:32} | ♥{s['health']['hearts']:2d} ({s['extraHealth']:26}) | all:{s['allRollsMod']:2d} attr:{a} eff:{e} | {s['extraAction']}"
        )


if __name__ == "__main__":
    main()
