"""Parsea _work/tables_lines.json (secci\u00f3n TABLAS del manual) -> _work/tables_final.json.

Salida: lista de {name, folder[], formula, description(HTML), results:[{range:[lo,hi], text(HTML)}], page}
Uso: python scripts/parse_tables.py   (valida al final; sale con c\u00f3digo 1 si hay errores)
"""
import json, re, sys, html
from collections import OrderedDict

SRC = "_work/tables_lines.json"
OUT = "_work/tables_final.json"
SHY = "\u00ad"

# La fuente nusaliver pierde acentos/e\u00f1es en los t\u00edtulos: se restauran por palabra.
WORDFIX = {
    "OBSTACULOS": "obst\u00e1culos", "ORIGENES": "or\u00edgenes", "HEROES": "h\u00e9roes", "HEROE": "h\u00e9roe",
    "MOTIVACION": "motivaci\u00f3n", "BOTIN": "bot\u00edn", "FICCION": "ficci\u00f3n", "MONTANA": "monta\u00f1a",
    "EXTRANO": "extra\u00f1o", "EPICO": "\u00e9pico", "MAGICO": "m\u00e1gico",
}
PROPER = {"alfheim": "Alfheim", "warp": "Warp", "shell": "Shell", "fantasma": "Fantasma"}


def fix_title(s, proper_keep=("alfheim", "warp", "shell")):
    """MAY\u00daSCULAS sin acentos -> frase con acentos restaurados y nombres propios."""
    words = []
    for w in s.split():
        lw = WORDFIX.get(w, w.lower())
        if lw in proper_keep:
            lw = PROPER[lw]
        words.append(lw)
    t = " ".join(words)
    return t[:1].upper() + t[1:]


# nombres de monstruo (MAY\u00daSCULAS con acentos correctos) -> frase, conservando propios
MONSTER_PROPER = {"agnar": "Agnar", "azatoth": "Azatoth", "yog": "YOG", "dagun": "Dagun", "udin": "Udin"}


def fix_monster(s):
    out = []
    for w in s.split():
        m = re.match(r"^(\W*)(\w+)(\W*)$", w, re.U)
        if m and m.group(2).lower() in MONSTER_PROPER:
            w = m.group(1) + MONSTER_PROPER[m.group(2).lower()] + m.group(3)
        else:
            w = w.lower()
        out.append(w)
    t = " ".join(out)
    # primera letra alfab\u00e9tica en may\u00fascula (p.ej. "\u00a1infernales!")
    return re.sub(r"[^\W\d_]", lambda m: m.group(0).upper(), t, count=1)


# ---------------------------------------------------------------- spans -> runs
def line_chars(spans):
    """-> lista de (char, bold, italic)"""
    out = []
    for font, size, text in spans:
        b = "Bold" in font
        i = "Italic" in font
        for c in text:
            out.append((c, b, i))
    return out


def join_lines(lines):
    """Une l\u00edneas envueltas (listas de chars); quita guion blando uniendo la palabra."""
    res = []
    for ln in lines:
        ln = list(ln)
        if res:
            # elimina espacios finales de lo acumulado
            if res and res[-1][0] == SHY:
                res.pop()  # une la palabra
            else:
                while res and res[-1][0] in " \t":
                    res.pop()
                res.append((" ", False, False))
            while ln and ln[0][0] in " \t":
                ln.pop(0)
        res.extend(ln)
    while res and res[-1][0] in " \t":
        res.pop()
    return res


def to_html(chars):
    """Runs en <strong>/<em>, con escape HTML y espacios normalizados."""
    # normaliza espacios/tabs
    norm = []
    for c, b, i in chars:
        if c == SHY:
            continue
        if c in " \t\u00a0":
            if norm and norm[-1][0] == " ":
                # espacio duplicado: conserva el negrita solo si ambos lo son
                norm[-1] = (" ", norm[-1][1] and b, norm[-1][2] and i)
                continue
            c = " "
        norm.append((c, b, i))
    # los espacios no deben ser portadores de formato aislado
    for k, (c, b, i) in enumerate(norm):
        if c == " ":
            pb = norm[k - 1][1] if k > 0 else b
            nb = norm[k + 1][1] if k + 1 < len(norm) else b
            pi = norm[k - 1][2] if k > 0 else i
            ni = norm[k + 1][2] if k + 1 < len(norm) else i
            norm[k] = (c, pb and nb, pi and ni)
    s = ""
    cur_b = cur_i = False
    for c, b, i in norm:
        if cur_b and not b:
            s += "</strong>"
        if cur_i and not i:
            s += "</em>"
        if i and not cur_i:
            s += "<em>"
        if b and not cur_b:
            s += "<strong>"
        cur_b, cur_i = b, i
        s += html.escape(c, quote=False)
    if cur_i:
        s += "</em>"
    if cur_b:
        s += "</strong>"
    # cierra/abre redundantes (</strong><strong>) y espacios al borde del formato
    s = s.replace("</strong><strong>", "").replace("</em><em>", "")
    s = re.sub(r"(<strong>|<em>)\s+", lambda m: " " + m.group(1), s)
    s = re.sub(r"\s+(</strong>|</em>)", lambda m: m.group(1) + " ", s)
    return re.sub(r"\s+", " ", s).strip()


def row_html(chars):
    """'N: texto' -> (n, html). **Nombre:** solo si lo anterior al primer ':' es negrita."""
    txt = "".join(c for c, _, _ in chars)
    m = re.match(r"\s*(\d+)\s*:\s*", txt)
    assert m, txt
    n = int(m.group(1))
    body = chars[m.end():]
    btxt = "".join(c for c, _, _ in body)
    k = btxt.find(":")
    name_bold = False
    if k > 0:
        pre = body[:k]
        letters = [x for x in pre if x[0].strip()]
        name_bold = bool(letters) and all(x[1] for x in letters)
    if name_bold:
        name = to_html([(c, False, False) for c, _, _ in body[:k]])
        rest = to_html([(c, False, i) for c, _, i in body[k + 1:]])
        return n, f"<strong>{name.strip()}</strong>: {rest}".strip()
    return n, to_html([(c, False, i) for c, _, i in body])


# ---------------------------------------------------------------- parseo
ROWRE = re.compile(r"^\s*\d+\s*:")
TITLERE = re.compile(r"^(\d*)D(\d+)\s+(.+)$")


def classify(font, size, text=""):
    if not font.startswith("Calibri") and text and not re.search(r"[A-Za-z0-9]", text):
        return "accent"
    if font.startswith("Calibri"):
        return "body"
    if font == "Chalkduster":
        return "pagenum"
    if font == "FlatBread" and size > 25:
        return "runhead"  # "TABLAS"
    if font == "nusaliver" and size >= 18:
        return "cat"
    if font == "nusaliver" and size == 11.0:
        return "title"
    return "accent"  # ', ~ sueltos (acentos de la fuente decorativa)


def main():
    lines = json.load(open(SRC, encoding="utf-8"))
    tables = []
    cur = None

    def new_table(name, folder, die, page):
        nonlocal cur
        cur = OrderedDict(name=name, folder=folder, formula=die, description="", page=page,
                          _rows=[], _notes=[])
        tables.append(cur)

    cat = None
    # 1) monstruos selector y botines no llevan t\u00edtulo de tabla: se tratan por p\u00e1gina/categor\u00eda
    for ln in lines:
        p = ln["p"]
        text_full = "".join(t for f, s, t in ln["spans"])
        k = classify(ln["spans"][0][0], ln["spans"][0][1], text_full)
        text = "".join(t for f, s, t in ln["spans"])
        if k in ("pagenum", "runhead", "accent"):
            continue
        if k == "cat":
            raw = text.strip()
            cat = fix_title(raw)
            # categor\u00eda nueva: sin tabla abierta hasta ver t\u00edtulo (o fila para tablas sin t\u00edtulo)
            if cur is not None and cur["_cat"] != raw:
                cur = None
            cat_raw = raw
            cat_page = p
            continue
        if k == "title":
            m = TITLERE.match(text.strip())
            if not m:
                continue  # acento suelto en cuerpo 11
            die = f"{m.group(1) or 1}d{m.group(2)}"
            name = fix_title(m.group(3))
            new_table(name, None, die, p)
            cur["_cat"] = cat_raw
            continue
        # body
        if cur is None:
            new_table(None, None, None, p)  # tabla sin t\u00edtulo (monstruos, bot\u00edn)
            cur["_cat"] = cat_raw
            cur["name"] = cat
        cur["_lines"] = cur.get("_lines", [])
        cur["_lines"].append(ln)

    # 2) filas
    for t in tables:
        t["results"] = []
        cat_raw = t.pop("_cat")
        t.pop("_rows"), t.pop("_notes")
        lns = t.pop("_lines")
        if cat_raw == "SELECCIONADOR DE MONSTRUOS":
            parse_selector(t, lns)
        else:
            rows, cur_row = [], None
            for ln in lns:
                ch = line_chars(ln["spans"])
                txt = "".join(c for c, _, _ in ch)
                if ROWRE.match(txt):
                    cur_row = [ch]
                    rows.append(cur_row)
                else:
                    assert cur_row is not None, ("continuaci\u00f3n sin fila", ln)
                    cur_row.append(ch)
            for r in rows:
                n, h = row_html(join_lines(r))
                t["results"].append({"range": [n, n], "text": h})
            if t["formula"] is None:
                t["formula"] = f"1d{max(r['range'][1] for r in t['results'])}"
        t["folder"] = folder_for(cat_raw, t)
        if cat_raw.startswith("BOTIN"):
            t["name"] = loot_name(cat_raw)
    # nombres de botines/categor\u00edas sin t\u00edtulo
    out = [OrderedDict(name=t["name"], folder=t["folder"], formula=t["formula"],
                       description=t["description"], results=t["results"], page=t["page"])
           for t in tables]
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    errs = validate(out)
    summary(out)
    if errs:
        print("\nERRORES:")
        print("\n".join(errs))
        sys.exit(1)
    print("\nValidaci\u00f3n OK")


def loot_name(raw):
    n = fix_title(raw)  # "Bot\u00edn ciencia ficci\u00f3n" / "Bot\u00edn monta\u00f1a fantasma"
    n = n.replace("Bot\u00edn monta\u00f1a fantasma", "Bot\u00edn de Monta\u00f1a Fantasma")
    n = n.replace("Bot\u00edn ciencia ficci\u00f3n", "Bot\u00edn de ciencia ficci\u00f3n")
    return n


def folder_for(cat_raw, t):
    if cat_raw == "LOCALIZACIONES":
        return ["Localizaciones"]
    if cat_raw == "OBSTACULOS":
        return ["Obst\u00e1culos"]
    if cat_raw == "OBJETIVOS":
        return ["Objetivos"]
    if cat_raw == "ORIGENES DE LOS HEROES":
        return ["H\u00e9roes", "Or\u00edgenes de los h\u00e9roes"]
    if cat_raw == "LO ESENCIAL DEL HEROE":
        return ["H\u00e9roes", "Lo esencial del h\u00e9roe"]
    if cat_raw == "SELECCIONADOR DE MONSTRUOS":
        return ["Monstruos", "Seleccionador de monstruos"]
    if cat_raw == "CREADOR DE MONSTRUOS":
        return ["Monstruos", "Creador de monstruos"]
    if cat_raw.startswith("BOTIN"):
        return ["Bot\u00edn"]
    raise ValueError(cat_raw)


def parse_selector(t, lns):
    """Seleccionador de monstruos: filas 'N: NOMBRE   <pag|***>' (1d100, p\u00e1ginas 388-389).
    '***' = entrada alternativa que crea el DJ (nota al pie)."""
    t["formula"] = "1d100"
    t["name"] = "Seleccionador de monstruos"
    byrow = OrderedDict()
    notes = []
    for ln in lns:
        ch = line_chars(ln["spans"])
        if ln["y"] > 585:  # nota al pie
            notes.append((ln["p"], ch))
            continue
        byrow.setdefault((ln["p"], round(ln["y"])), []).append((ln["x"], ch))
    for key, parts in byrow.items():
        parts.sort(key=lambda a: a[0])
        txt = " ".join("".join(c for c, _, _ in ch) for _, ch in parts)
        txt = re.sub(r"\s+", " ", txt.replace(SHY, "")).strip()
        m = re.match(r"^(\d+):\s*(.*?)\s*(\d{2,3}|\*\*\*)$", txt)
        assert m, txt
        n, name, ref = int(m.group(1)), m.group(2).strip(), m.group(3)
        name = fix_monster(name)
        if ref == "***":
            h = f"<strong>{html.escape(name, quote=False)}</strong> ***"
        else:
            h = f"<strong>{html.escape(name, quote=False)}</strong> (p\u00e1g. {ref})"
        t["results"].append({"range": [n, n], "text": h})
    # nota: se toma de la primera p\u00e1gina (se repite igual en la segunda)
    first = [c for p, c in notes if p == min(p for p, _ in notes)]
    t["description"] = to_html(join_lines(first)).replace("*** ", "*** ", 1)
    t["description"] = "<p>" + t["description"] + "</p>"


# ---------------------------------------------------------------- validaci\u00f3n
def validate(tabs):
    errs = []
    names = set()
    for t in tabs:
        tag = f"[{'/'.join(t['folder'])}] {t['name']} (p.{t['page']})"
        if (tuple(t["folder"]), t["name"]) in names:
            errs.append(f"{tag}: nombre duplicado")
        names.add((tuple(t["folder"]), t["name"]))
        m = re.match(r"^1d(\d+)$", t["formula"])
        if not m:
            errs.append(f"{tag}: f\u00f3rmula rara {t['formula']}")
            continue
        N = int(m.group(1))
        seen = []
        for r in t["results"]:
            lo, hi = r["range"]
            seen.extend(range(lo, hi + 1))
            txt = r["text"]
            if not re.sub(r"<[^>]+>", "", txt).strip():
                errs.append(f"{tag}: fila vac\u00eda {r['range']}")
            plain = re.sub(r"<[^>]+>", "", txt)
            if "TABLAS" in plain or SHY in txt or "\t" in txt:
                errs.append(f"{tag}: basura en {r['range']}: {txt[:60]}")
            if re.search(r"\s{2,}", txt) or txt != txt.strip():
                errs.append(f"{tag}: espacios raros en {r['range']}")
            if re.search(r"\b3[78]\d\b\s*$", plain) and "p\u00e1g" not in plain:
                errs.append(f"{tag}: posible n\u00ba de p\u00e1gina al final de {r['range']}: {plain[-30:]}")
            if re.search(r"\d+:\s*$", plain) or re.search(r"\s\d{1,3}:\s", plain) and False:
                errs.append(f"{tag}: fila fusionada {r['range']}")
            if txt.count("<strong>") != txt.count("</strong>"):
                errs.append(f"{tag}: etiquetas desbalanceadas {r['range']}")
        if sorted(seen) != list(range(1, N + 1)):
            miss = sorted(set(range(1, N + 1)) - set(seen))
            dup = sorted({x for x in seen if seen.count(x) > 1})
            errs.append(f"{tag}: cobertura mala 1..{N}; faltan {miss} duplicados {dup}")
    return errs


def summary(tabs):
    from collections import Counter
    c = OrderedDict()
    for t in tabs:
        c.setdefault(" / ".join(t["folder"]), []).append(f"{t['name']} [{t['formula']}]")
    print(f"{len(tabs)} tablas")
    for k, v in c.items():
        print(f"- {k}: {len(v)}")
        for x in v:
            print(f"    {x}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
