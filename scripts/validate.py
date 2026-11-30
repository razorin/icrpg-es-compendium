"""Valida integridad completa de module.json, packs-src/, assets/ y packs/ compilados."""
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

MODULE = "icrpg-es-compendium"
ID_RE = re.compile(r"^[A-Za-z0-9]{16}$")
UUID_RE = re.compile(r"@UUID\[Compendium\.icrpg-es-compendium\.([a-z0-9-]+)\.([A-Za-z]+)\.([A-Za-z0-9]{16})\]")
BOM = b"\xef\xbb\xbf"


def check_no_bom_json(path: str, errs: list):
    raw = open(path, "rb").read()
    if raw.startswith(BOM):
        errs.append(f"{path}: contiene BOM UTF-8")
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception as e:
        errs.append(f"{path}: JSON inválido ({e})")
        return None


def main():
    errs = []

    # 1) module.json
    mod = check_no_bom_json("module.json", errs)
    if not mod:
        print("\n".join(errs))
        sys.exit(1)

    assert mod["id"] == MODULE
    pack_defs = {p["name"]: p for p in mod.get("packs", [])}
    if set(pack_defs) != {"monsters", "spells", "tables"}:
        errs.append(f"module.json: packs inesperados {list(pack_defs)}")

    # 2) Cargar todos los documentos y carpetas por pack
    docs_by_pack = {}
    folders_by_pack = {}
    all_keys = {}
    uuids_to_check = []
    asset_paths = []

    for pname, pdef in pack_defs.items():
        pdir = os.path.join("packs-src", pname)
        if not os.path.isdir(pdir):
            errs.append(f"Falta directorio fuente {pdir}")
            continue
        docs_by_pack[pname] = {}
        folders_by_pack[pname] = {}
        seen_ids = set()

        for root, _, files in os.walk(pdir):
            for fn in sorted(files):
                if not fn.endswith(".json"):
                    continue
                fp = os.path.join(root, fn)
                d = check_no_bom_json(fp, errs)
                if d is None:
                    continue

                did = d.get("_id", "")
                key = d.get("_key", "")
                if not ID_RE.match(did):
                    errs.append(f"{fp}: _id inválido '{did}'")
                if did in seen_ids:
                    errs.append(f"{fp}: _id duplicado '{did}' en {pname}")
                seen_ids.add(did)
                if key in all_keys:
                    errs.append(f"{fp}: _key duplicado '{key}' (ya en {all_keys[key]})")
                all_keys[key] = fp

                if fn == "_folder.json":
                    if key != f"!folders!{did}":
                        errs.append(f"{fp}: _key de carpeta inválido '{key}'")
                    if d.get("type") != pdef["type"]:
                        errs.append(f"{fp}: type de carpeta '{d.get('type')}' != '{pdef['type']}'")
                    folders_by_pack[pname][did] = (fp, d)
                else:
                    docs_by_pack[pname][did] = (fp, d)

        # Verificar LevelDB compilado
        ldir = pdef["path"]
        if not os.path.isdir(ldir):
            errs.append(f"Falta pack compilado {ldir}")
        else:
            files = os.listdir(ldir)
            data_bytes = sum(
                os.path.getsize(os.path.join(ldir, f))
                for f in files
                if f.endswith((".ldb", ".log"))
            )
            if data_bytes == 0:
                errs.append(f"Pack compilado vacío: {ldir}")

    # 3) Validar referencias de carpetas dentro de cada pack
    for pname in pack_defs:
        fmap = folders_by_pack.get(pname, {})
        for fid, (fp, fd) in fmap.items():
            parent = fd.get("folder")
            if parent is not None and parent not in fmap:
                errs.append(f"{fp}: carpeta padre '{parent}' no existe en {pname}")
        for did, (fp, d) in docs_by_pack.get(pname, {}).items():
            fid = d.get("folder")
            if fid is not None and fid not in fmap:
                errs.append(f"{fp}: folder '{fid}' no existe en {pname}")

    # 4) Validar esquema específico de Monstruos
    monsters = docs_by_pack.get("monsters", {})
    if len(monsters) != 48:
        errs.append(f"monsters: se esperaban 48, hay {len(monsters)}")
    for did, (fp, d) in monsters.items():
        if d.get("_key") != f"!actors!{did}":
            errs.append(f"{fp}: _key inválido")
        if d.get("type") != "monster":
            errs.append(f"{fp}: type != monster")
        s = d["system"]
        if not (0 <= s["health"]["hearts"] <= 10) or not (0 <= s["health"]["max"] <= 100):
            errs.append(f"{fp}: salud fuera de rango DataModel {s['health']}")
        for grp in ("attributes", "efforts"):
            for k, v in s[grp].items():
                if not isinstance(v, int) or not (-10 <= v <= 10):
                    errs.append(f"{fp}: {grp}.{k}={v} fuera de [-10,10]")
        if not (-10 <= s["allRollsMod"] <= 10):
            errs.append(f"{fp}: allRollsMod={s['allRollsMod']} fuera de [-10,10]")
        if not s.get("monsterActions"):
            errs.append(f"{fp}: sin acciones")
        asset_paths.append((fp, d.get("img", "")))
        asset_paths.append((fp, d.get("prototypeToken", {}).get("texture", {}).get("src", "")))

    # 5) Validar esquema específico de Conjuros
    spells = docs_by_pack.get("spells", {})
    if len(spells) != 95:
        errs.append(f"spells: se esperaban 95, hay {len(spells)}")
    if len(folders_by_pack.get("spells", {})) != 15:  # 3 tipos + 12 niveles
        errs.append(f"spells: se esperaban 15 carpetas (3 tipos + 12 niveles), hay {len(folders_by_pack.get('spells', {}))}")
    for did, (fp, d) in spells.items():
        if d.get("_key") != f"!items!{did}":
            errs.append(f"{fp}: _key inválido")
        if d.get("type") != "spell":
            errs.append(f"{fp}: type != spell")
        s = d["system"]
        if s.get("spellType") not in ("Arcano", "Sagrado", "Infernal"):
            errs.append(f"{fp}: spellType raro '{s.get('spellType')}'")
        if s.get("spellLevel") not in (1, 2, 3, 4):
            errs.append(f"{fp}: spellLevel raro '{s.get('spellLevel')}'")
        if re.search(r"</?(p|em|strong|div|br)\b", s.get("description", "")):
            errs.append(f"{fp}: HTML crudo en description de conjuro (icrpgme usa texto plano)")
        if not s.get("description", "").strip():
            errs.append(f"{fp}: description vacía")

    # 6) Validar esquema específico de Tablas (v13/v14)
    tables = docs_by_pack.get("tables", {})
    if len(tables) != 29:
        errs.append(f"tables: se esperaban 29, hay {len(tables)}")
    for did, (fp, d) in tables.items():
        if d.get("_key") != f"!tables!{did}":
            errs.append(f"{fp}: _key inválido")
        m = re.match(r"^1d(\d+)$", d.get("formula", ""))
        if not m:
            errs.append(f"{fp}: fórmula inválida '{d.get('formula')}'")
            continue
        nmax = int(m.group(1))
        covered = []
        uuids_to_check.extend((fp, u) for u in UUID_RE.findall(d.get("description", "")))
        for r in d.get("results", []):
            rid = r.get("_id", "")
            if not ID_RE.match(rid):
                errs.append(f"{fp}: result _id inválido '{rid}'")
            if r.get("_key") != f"!tables.results!{did}.{rid}":
                errs.append(f"{fp}: result _key inválido '{r.get('_key')}'")
            if "text" in r:
                errs.append(f"{fp}: usa campo legado 'text' en lugar de 'description'")
            if not r.get("description", "").strip():
                errs.append(f"{fp}: result sin description en rango {r.get('range')}")
            lo, hi = r["range"]
            covered.extend(range(lo, hi + 1))
            asset_paths.append((fp, r.get("img", "")))
            uuids_to_check.extend((fp, u) for u in UUID_RE.findall(r.get("description", "")))
        if sorted(covered) != list(range(1, nmax + 1)):
            errs.append(f"{fp}: cobertura {len(covered)} != 1..{nmax}")

    # 7) Validar rutas de assets locales del módulo
    for fp, img in asset_paths:
        prefix = f"modules/{MODULE}/"
        if img.startswith(prefix):
            rel = img[len(prefix):]
            if not os.path.isfile(rel):
                errs.append(f"{fp}: asset inexistente '{rel}'")

    # 8) Validar todos los @UUID cruzados
    type_for_pack = {"monsters": "Actor", "spells": "Item", "tables": "RollTable"}
    for fp, (pack, dtype, tid) in uuids_to_check:
        if pack not in docs_by_pack:
            errs.append(f"{fp}: @UUID apunta a pack desconocido '{pack}'")
        elif dtype != type_for_pack[pack]:
            errs.append(f"{fp}: @UUID tipo '{dtype}' != '{type_for_pack[pack]}'")
        elif tid not in docs_by_pack[pack]:
            errs.append(f"{fp}: @UUID roto {pack}.{dtype}.{tid}")

    if errs:
        print(f"FALLÓ VALIDACIÓN ({len(errs)} errores):")
        for e in errs[:50]:
            print("  -", e)
        sys.exit(1)

    print(
        f"VALIDACIÓN OK: "
        f"{len(monsters)} monstruos, "
        f"{len(spells)} conjuros ({len(folders_by_pack['spells'])} carpetas), "
        f"{len(tables)} tablas ({len(folders_by_pack['tables'])} carpetas), "
        f"{len(uuids_to_check)} @UUID verificados, "
        f"0 errores."
    )


if __name__ == "__main__":
    main()
