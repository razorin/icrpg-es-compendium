"""Genera el pack packs-src/spells/ con carpetas anidadas Tipo > Nivel (I..IV) e ítems type='spell'."""
import hashlib
import html
import json
import os
import re
import shutil
import sys
import unicodedata

sys.stdout.reconfigure(encoding="utf-8")

MODULE = "icrpg-es-compendium"
OUT_DIR = "packs-src/spells"

TYPE_META = {
    "Arcano": {
        "folder": "Arcanos",
        "slug": "arcanos",
        "color": "#2b4c7e",
        "sort": 100000,
        "img": "icons/svg/aura.svg",
    },
    "Sagrado": {
        "folder": "Sagrados",
        "slug": "sagrados",
        "color": "#a67c2e",
        "sort": 200000,
        "img": "icons/svg/sun.svg",
    },
    "Infernal": {
        "folder": "Infernales",
        "slug": "infernales",
        "color": "#7a1f1f",
        "sort": 300000,
        "img": "icons/svg/fire.svg",
    },
}

ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV"}


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def mkid(key: str) -> str:
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]


def html_to_plain(s: str) -> str:
    """icrpgme muestra item.system.description en <textarea> y con {{...}} en chat: texto plano limpio."""
    s = re.sub(r"</p>\s*<p>", "\n\n", s)
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s).strip()


def write_json(path: str, data: dict):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def main():
    spells = json.load(open("_work/spells_final.json", encoding="utf-8"))

    if os.path.exists(OUT_DIR):
        shutil.rmtree(OUT_DIR)
    os.makedirs(OUT_DIR, exist_ok=True)

    # 1) Crear carpetas Tipo > Nivel
    level_folder_ids = {}
    for stype, meta in TYPE_META.items():
        type_fid = mkid(f"folder:spell:{stype}")
        type_dir = os.path.join(OUT_DIR, meta["slug"])
        write_json(
            os.path.join(type_dir, "_folder.json"),
            {
                "_id": type_fid,
                "_key": f"!folders!{type_fid}",
                "name": meta["folder"],
                "type": "Item",
                "folder": None,
                "sorting": "m",
                "sort": meta["sort"],
                "color": meta["color"],
                "description": f"Conjuros de tipo {stype.lower()} clasificados por nivel de poder.",
                "flags": {},
            },
        )
        for lvl in (1, 2, 3, 4):
            lvl_fid = mkid(f"folder:spell:{stype}:{lvl}")
            lvl_slug = f"nivel-{lvl}"
            lvl_dir = os.path.join(type_dir, lvl_slug)
            write_json(
                os.path.join(lvl_dir, "_folder.json"),
                {
                    "_id": lvl_fid,
                    "_key": f"!folders!{lvl_fid}",
                    "name": f"Nivel {ROMAN[lvl]}",
                    "type": "Item",
                    "folder": type_fid,
                    "sorting": "a",
                    "sort": lvl * 100000,
                    "color": None,
                    "description": "",
                    "flags": {},
                },
            )
            level_folder_ids[(stype, lvl)] = (lvl_fid, lvl_dir)

    # 2) Crear ítems de conjuro
    used_files = set()
    counts = {}
    for idx, s in enumerate(spells):
        stype = s["type"]
        lvl = int(s["level"])
        meta = TYPE_META[stype]
        folder_id, folder_dir = level_folder_ids[(stype, lvl)]

        doc_id = mkid(f"spell:{stype}:{lvl}:{slug(s['name'])}")
        fname = slug(s["name"])
        full_key = (folder_dir, fname)
        assert full_key not in used_files, f"Archivo duplicado: {full_key}"
        used_files.add(full_key)

        doc = {
            "_id": doc_id,
            "_key": f"!items!{doc_id}",
            "name": s["name"],
            "type": "spell",
            "img": meta["img"],
            "folder": folder_id,
            "sort": (idx + 1) * 1000,
            "ownership": {"default": 0},
            "effects": [],
            "system": {
                "description": html_to_plain(s["description"]),
                "bonuses": {
                    "attributes": {
                        "strength": 0,
                        "dexterity": 0,
                        "constitution": 0,
                        "intelligence": 0,
                        "wisdom": 0,
                        "charisma": 0,
                        "defense": 0,
                    },
                    "efforts": {
                        "basic": 0,
                        "weapons": 0,
                        "guns": 0,
                        "energy": 0,
                        "ultimate": 0,
                    },
                    "weight": {"carried": 0, "equipped": 0},
                },
                "equipped": False,
                "carried": False,
                "weight": 1,
                "spellType": stype,
                "spellLevel": lvl,
                "duration": s["duration"],
                "target": s["target"],
                "flavorText": s["flavorText"],
            },
            "flags": {
                MODULE: {
                    "source": f"ICRPG Master Edition pág. {s['page'] - 8}",
                }
            },
        }
        write_json(os.path.join(folder_dir, f"{fname}.json"), doc)
        counts[(stype, lvl)] = counts.get((stype, lvl), 0) + 1

    print(f"Generados {len(spells)} conjuros en {OUT_DIR} (3 carpetas tipo x 4 subcarpetas nivel)")
    for stype in TYPE_META:
        row = " / ".join(f"N{ROMAN[l]}:{counts.get((stype, l), 0)}" for l in (1, 2, 3, 4))
        tot = sum(counts.get((stype, l), 0) for l in (1, 2, 3, 4))
        print(f"  {stype:10} ({tot:2d}): {row}")


if __name__ == "__main__":
    main()
