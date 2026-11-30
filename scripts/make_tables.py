"""Genera el pack packs-src/tables/ en formato RollTable nativo de Foundry VTT v13/v14."""
import hashlib
import json
import os
import re
import shutil
import sys
import unicodedata

sys.stdout.reconfigure(encoding="utf-8")

MODULE = "icrpg-es-compendium"
OUT_DIR = "packs-src/tables"

TOP_FOLDER_META = {
    "Localizaciones": {"color": "#3b6e5c", "sort": 100000, "img": "icons/svg/mountain.svg"},
    "Obstáculos": {"color": "#8a4b2a", "sort": 200000, "img": "icons/svg/hazard.svg"},
    "Objetivos": {"color": "#2f5d8a", "sort": 300000, "img": "icons/svg/target.svg"},
    "Héroes": {"color": "#4e4278", "sort": 400000, "img": "icons/svg/cowled.svg"},
    "Monstruos": {"color": "#7a1f1f", "sort": 500000, "img": "icons/svg/skull.svg"},
    "Botín": {"color": "#9c7a26", "sort": 600000, "img": "icons/svg/chest.svg"},
}

SUB_FOLDER_SORT = {
    "Orígenes de los héroes": 100000,
    "Lo esencial del héroe": 200000,
    "Seleccionador de monstruos": 100000,
    "Creador de monstruos": 200000,
}

# Equivalencias entre nombres en Seleccionador de monstruos y nombre de Actor en el pack de monstruos
SELECTOR_ALIAS = {
    "volimo": "Volimos",
}


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def mkid(key: str) -> str:
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]


def write_json(path: str, data: dict):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def bold_loot_prefix(text: str) -> str:
    """Envuelve el nombre del objeto (antes del primer ':') en <strong> en tablas de botín."""
    if "<strong>" in text or ":" not in text:
        return text
    prefix, rest = text.split(":", 1)
    return f"<strong>{prefix.strip()}</strong>:{rest}"


def main():
    tables = json.load(open("_work/tables_final.json", encoding="utf-8"))
    monster_ids = json.load(open("_work/monster_ids.json", encoding="utf-8"))
    monster_lookup = {k.lower(): (k, v) for k, v in monster_ids.items()}

    if os.path.exists(OUT_DIR):
        shutil.rmtree(OUT_DIR)
    os.makedirs(OUT_DIR, exist_ok=True)

    # Precalcular IDs de todas las tablas para poder cruzar @UUID entre tablas
    table_ids = {}
    for t in tables:
        key = "table:" + "/".join(slug(x) for x in t["folder"]) + "/" + slug(t["name"])
        table_ids[t["name"]] = mkid(key)

    # 1) Crear carpetas jerárquicas
    folder_ids = {}
    folder_dirs = {}

    def ensure_folder(path_tuple):
        if path_tuple in folder_ids:
            return folder_ids[path_tuple], folder_dirs[path_tuple]
        parent_id = None
        if len(path_tuple) > 1:
            parent_id, parent_dir = ensure_folder(path_tuple[:-1])
        else:
            parent_dir = OUT_DIR

        name = path_tuple[-1]
        fid = mkid("folder:table:" + "/".join(path_tuple))
        fdir = os.path.join(parent_dir, slug(name))
        is_top = len(path_tuple) == 1
        top_meta = TOP_FOLDER_META.get(name, {})
        sort = top_meta.get("sort", SUB_FOLDER_SORT.get(name, 100000))
        # Carpetas con subcarpetas usan orden manual; hojas orden alfabético
        has_children = name in ("Héroes", "Monstruos")
        write_json(
            os.path.join(fdir, "_folder.json"),
            {
                "_id": fid,
                "_key": f"!folders!{fid}",
                "name": name,
                "type": "RollTable",
                "folder": parent_id,
                "sorting": "m" if has_children else "a",
                "sort": sort,
                "color": top_meta.get("color") if is_top else None,
                "description": "",
                "flags": {},
            },
        )
        folder_ids[path_tuple] = fid
        folder_dirs[path_tuple] = fdir
        return fid, fdir

    linked_monsters = 0
    for idx, t in enumerate(tables):
        folder_id, folder_dir = ensure_folder(tuple(t["folder"]))
        tid = table_ids[t["name"]]
        top_cat = t["folder"][0]
        table_img = TOP_FOLDER_META.get(top_cat, {}).get("img", "icons/svg/d20-grey.svg")

        description = t["description"] or ""
        if t["name"] == "Seleccionador de monstruos":
            mejora_id = table_ids["Mejora del monstruo"]
            description = description.replace(
                "<strong>Mejora del monstruo</strong>",
                f"@UUID[Compendium.{MODULE}.tables.RollTable.{mejora_id}]{{Mejora del monstruo}}",
            )

        results = []
        for r_idx, r in enumerate(t["results"]):
            lo, hi = r["range"]
            rid = mkid(f"result:{tid}:{lo}-{hi}:{r_idx}")
            text = r["text"]
            res_img = "icons/svg/d20-black.svg"

            if t["name"] == "Seleccionador de monstruos":
                m = re.match(r"^<strong>([^<]+)</strong> \(pág\. (\d+)\)$", text)
                if m:
                    nm, pg = m.group(1), m.group(2)
                    canon = SELECTOR_ALIAS.get(nm.lower(), nm)
                    hit = monster_lookup.get(canon.lower())
                    if hit:
                        actor_name, info = hit
                        text = (
                            f"@UUID[Compendium.{MODULE}.monsters.Actor.{info['_id']}]"
                            f"{{{actor_name}}} (pág. {pg})"
                        )
                        res_img = info["img"]
                        linked_monsters += 1
            elif top_cat == "Botín":
                text = bold_loot_prefix(text)
                # Enlazar referencias cruzadas a otras tablas de botín
                text = text.replace(
                    "BOTÍN ANTIGUO",
                    f"@UUID[Compendium.{MODULE}.tables.RollTable.{table_ids['Botín antiguo']}]{{Botín antiguo}}",
                )
                text = text.replace(
                    "BOTÍN CIENCIA FICCIÓN",
                    f"@UUID[Compendium.{MODULE}.tables.RollTable.{table_ids['Botín de ciencia ficción']}]{{Botín de ciencia ficción}}",
                )

            # Formato nativo Foundry v13/v14 para TableResult (description + name + documentUuid)
            results.append(
                {
                    "_id": rid,
                    "_key": f"!tables.results!{tid}.{rid}",
                    "type": "text",
                    "name": "",
                    "description": text,
                    "img": res_img,
                    "documentUuid": None,
                    "weight": 1,
                    "range": [lo, hi],
                    "drawn": False,
                    "flags": {},
                }
            )

        doc = {
            "_id": tid,
            "_key": f"!tables!{tid}",
            "name": t["name"],
            "img": table_img,
            "description": description,
            "results": results,
            "replacement": True,
            "displayRoll": True,
            "formula": t["formula"],
            "folder": folder_id,
            "sort": (idx + 1) * 1000,
            "ownership": {"default": 0},
            "flags": {
                MODULE: {
                    "source": f"ICRPG Master Edition pág. {t['page'] - 8}",
                }
            },
        }
        write_json(os.path.join(folder_dir, f"{slug(t['name'])}.json"), doc)

    print(
        f"Generadas {len(tables)} tablas en {OUT_DIR} "
        f"({sum(len(t['results']) for t in tables)} resultados; "
        f"{linked_monsters}/48 monstruos enlazados por @UUID en Seleccionador)"
    )


if __name__ == "__main__":
    main()
