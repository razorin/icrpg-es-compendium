#!/usr/bin/env python3
"""Parsea _work/spells_lines.json (CONJUROS, PDF 346-377) -> _work/spells_final.json."""
import json, re, html, collections, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, '_work', 'spells_lines.json')
OUT = os.path.join(ROOT, '_work', 'spells_final.json')

ROMAN = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5}
TYPES = {'ARCANOS': 'Arcano', 'SAGRADOS': 'Sagrado', 'INFERNALES': 'Infernal'}
NAME_RE = re.compile(r'^([IVX]+):\s*(.+?)\s*$')
SHY = '\u00ad'

# Nombres completos restaurados (la fuente nusaliver pierde acentos/eñes).
NAMES = {
    'CUALQUIER CONJURO DE INT DE LA GUIA DEL JUGADOR': 'Cualquier conjuro de INT de la Guía del jugador',
    'CUALQUIER CONJURO DE SAB DE LA GUIA DEL JUGADOR': 'Cualquier conjuro de SAB de la Guía del jugador',
    'CUALQUIER CONJURO SAGRADO DE MONTANA FANTASMA': 'Cualquier conjuro sagrado de Montaña Fantasma',
    'CUALQUIER CONJURO INFERNAL DE MONTANA FANTASMA': 'Cualquier conjuro infernal de Montaña Fantasma',
    'VORTICE': 'Vórtice', 'MUTAGENO': 'Mutágeno', 'EROSION': 'Erosión',
    'EL ULTIMO BAILE DE ZEKE': 'El último baile de Zeke',
    'MAQUINAS DE MOLOK': 'Máquinas de Molok',
    'GLIFO DE TELETRANSPORTE': 'Glifo de teletransporte',
    'DISTORSION TEMPORAL': 'Distorsión temporal',
    'CONFUSION': 'Confusión', 'BENDICION DE DURANDEL': 'Bendición de Durandel',
    'REACCION EN CADENA': 'Reacción en cadena',
    'AZOTE REL MPAGO': 'Azote relámpago',
    'APOCALIPTICA': 'Apocalíptica',
    'MARAVILLA ACUATICA': 'Maravilla acuática',
    'ASCENSION DE ZEKE': 'Ascensión de Zeke',
    'MURCIELAGO': 'Murciélago', 'MUTACION DE MOLOK': 'Mutación de Molok',
    'INMOLACION DE ZEKE': 'Inmolación de Zeke', 'POSESION': 'Posesión',
    'VORTICE DE LLAMAS': 'Vórtice de llamas', 'TRANSFUSION': 'Transfusión',
    'MELODIA DEL BOSQUE OSCURO': 'Melodía del bosque oscuro',
    'CIRCULO DE INVOCACION': 'Círculo de invocación',
    'ESFERA DE GARLAND': 'Esfera de Garland',
    'OBERTURA DE OLFAN': 'Obertura de Olfan',
    'LA GARRA DE LOS OGDRU': 'La garra de los Ogdru',
    'RECUERDOS DE XANARASATH': 'Recuerdos de Xanarasath',
    'ALIENTO DE UDIN': 'Aliento de Udin',
    'VENENO DE HORMIGA': 'Veneno de hormiga',
    'LENGUAS': 'Lenguas', 'GUADANA': 'Guadaña',
}
PROPER = {'zeke', 'molok', 'olfan', 'ogdru', 'udin', 'garland', 'durandel', 'xanarasath'}
STATS = {'FUE', 'DES', 'CON', 'INT', 'SAB', 'CAR', 'DJ'}
KEEP_UP = {'CERCA', 'LEJOS', 'CONTACTO', 'ALCANCE'}


def fix_name(raw):
    raw = raw.strip()
    if raw in NAMES:
        return NAMES[raw]
    words = raw.lower().split()
    words = [w.capitalize() if w in PROPER else w for w in words]
    s = ' '.join(words)
    return s[0].upper() + s[1:]


def norm_field(txt):
    txt = re.sub(r'\s+', ' ', txt.replace(SHY, '')).strip()
    out = []
    for tok in txt.split(' '):
        core = re.sub(r'[^\wÁÉÍÓÚÑ]', '', tok)
        if core in STATS or core in KEEP_UP:
            out.append(tok)
        else:
            out.append(tok.lower())
    s = ' '.join(out)
    s = s.replace('/ ', '/')
    return s[0].upper() + s[1:] if s else s


def join_lines(lines):
    """Une líneas envueltas; guion blando une la palabra."""
    s = ''
    for ln in lines:
        if s.endswith(SHY):
            s = s[:-1] + ln.lstrip()
        elif s and not s.endswith(' '):
            s += ' ' + ln.lstrip()
        else:
            s += ln
    return re.sub(r'[ \t]+', ' ', s).strip()


def render_runs(spans):
    """HTML de una línea de descripción; Calibri-Italic inline => <em>."""
    out = ''
    for f, sz, t in spans:
        t = html.escape(t, quote=False)
        out += f'<em>{t}</em>' if 'Italic' in f else t
    return out


def main():
    lines = json.load(open(SRC, encoding='utf-8'))
    spells = []
    cur = None
    stype = None
    field = None  # 'desc','target','duration','flavor'
    last = None   # (page,y) de la última línea de descripción

    def close_para(c):
        pass

    for l in lines:
        p, y, spans = l['p'], l['y'], l['spans']
        f0, sz0, t0 = spans[0]
        full = ''.join(s[2] for s in spans).strip()
        if f0 == 'Chalkduster' or (f0 == 'FlatBread' and sz0 > 20):
            continue
        if f0 == 'FlatBread':
            m = re.match(r'^CONJUROS\s+(\w+)$', full)
            if m:
                stype = TYPES[m.group(1)]
            continue  # '~' y adornos
        if f0 == 'nusaliver':
            m = NAME_RE.match(t0)
            if m and m.group(1) in ROMAN:
                cur = {'name': fix_name(m.group(2)), 'type': stype,
                       'level': ROMAN[m.group(1)], 'target': [], 'duration': [],
                       'flavor': [], 'paras': [[]], 'page': p}
                spells.append(cur)
                field = 'desc'
                last = (p, y)
            continue  # separadores
        if cur is None or not full:
            continue
        if f0 == 'Calibri-Bold':
            key = full.upper()
            if key.startswith('OBJETIVO'):
                field = 'target'
                cur['target'].append(re.sub(r'^OBJETIVO\s*:\s*', '', full, flags=re.I))
            elif key.startswith('DURACI'):
                field = 'duration'
                cur['duration'].append(re.sub(r'^DURACI[ÓO]N\s*:\s*', '', full, flags=re.I))
            elif field in ('target', 'duration'):
                cur[field].append(full)
            continue
        all_italic = all('Italic' in s[0] for s in spans)
        if field == 'duration' and all_italic:
            field = 'flavor'
        if field == 'flavor':
            if all_italic:
                cur['flavor'].append(''.join(s[2] for s in spans))
            continue
        if field == 'desc' or field is None:
            if last and last[0] == p and y - last[1] > 16 and cur['paras'][-1]:
                cur['paras'].append([])
            cur['paras'][-1].append(render_runs(spans))
            last = (p, y)

    result = []
    for s in spells:
        paras = [join_lines(pl) for pl in s['paras'] if pl]
        result.append({
            'name': s['name'], 'type': s['type'], 'level': s['level'],
            'target': norm_field(join_lines(s['target'])),
            'duration': norm_field(join_lines(s['duration'])),
            'flavorText': join_lines(s['flavor']),
            'description': ''.join(f'<p>{x}</p>' for x in paras),
            'page': s['page'],
        })
    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)

    cnt = collections.Counter((r['type'], r['level']) for r in result)
    print('Total:', len(result))
    for k in sorted(cnt):
        print(k, cnt[k])
    print('Por tipo:', dict(collections.Counter(r['type'] for r in result)))
    print('Campos vacíos:')
    for r in result:
        miss = [k for k in ('target', 'duration', 'flavorText', 'description') if not r[k]]
        if miss:
            print(' ', r['name'], r['page'], miss)
    print('Multi-párrafo:', [r['name'] for r in result if r['description'].count('<p>') > 1])


if __name__ == '__main__':
    main()
