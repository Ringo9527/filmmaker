#!/usr/bin/env python3
"""把三个开源数据集压成自用工具需要的字段，注入单文件 HTML。"""
import json, re, html, os, pathlib

BASE = pathlib.Path(os.environ.get('FILMMAKER_DATA', pathlib.Path(__file__).resolve().parent))

# ---- 机身「系列」归类（品牌 → 系列 → 型号）----
import re as _re
LINE_RULES = {
    'ARRI': [(r'^ALEXA', 'ALEXA'), (r'^AMIRA', 'AMIRA'), (r'^ARRICAM', 'ARRICAM'), (r'^ARRIFLEX', 'ARRIFLEX')],
    'Blackmagic Design': [(r'^URSA Cine', 'URSA Cine'), (r'^URSA Mini', 'URSA Mini'),
                          (r'^URSA Broadcast', 'URSA Broadcast'), (r'^Pocket', 'Pocket Cinema Camera'),
                          (r'^Cinema Camera', 'Cinema Camera'), (r'^PYXIS', 'PYXIS'),
                          (r'^Studio', 'Studio Camera'), (r'^Micro', 'Micro Studio Camera')],
    'Canon': [(r'^EOS C', 'EOS C'), (r'^EOS R', 'EOS R'), (r'^EOS', 'EOS'),
              (r'^C\d', 'C 系列（Cinema EOS）'), (r'^R\d', 'R 系列')],
    'DJI': [(r'^Osmo', 'Osmo'), (r'^Ronin', 'Ronin 4D')],
    'Fujifilm': [(r'^GFX', 'GFX'), (r'^X', 'X 系列')],
    'Kinefinity': [(r'^MAVO', 'MAVO'), (r'^TERRA', 'TERRA')],
    'Leica': [(r'^SL', 'SL')],
    'Nikon': [(r'^Z', 'Z 系列')],
    'Panasonic': [(r'^LUMIX', 'LUMIX'), (r'^VariCam', 'VariCam'), (r'^AU-', 'AU-EVA')],
    'Panavision': [(r'^Panaflex', 'Panaflex'), (r'^Millen', 'Millennium'), (r'^Panastar', 'Panastar'),
                   (r'^Super Panavision', 'Super Panavision 70'), (r'^Ultra Panavision', 'Ultra Panavision 70'),
                   (r'^System 65', 'System 65')],
    'RED': [(r'^DSMC2', 'DSMC2'), (r'^EPIC', 'EPIC'), (r'^KOMODO', 'KOMODO'), (r'^RANGER', 'RANGER'),
            (r'^RAVEN', 'RAVEN'), (r'^RED ONE', 'RED ONE'), (r'^SCARLET', 'SCARLET'),
            (r'^V-RAPTOR', 'V-RAPTOR'), (r'^WEAPON', 'WEAPON')],
    'Sony': [(r'^VENICE', 'VENICE'), (r'^BURANO', 'BURANO'), (r'^FX', 'FX'), (r'^FR7', 'FR7'),
             (r'^PXW', 'PXW'), (r'^F\d', 'F 系列'), (r'^Alpha', 'Alpha'), (r'^ZV', 'ZV')],
    'Z CAM': [(r'^E2', 'E2')], 'Z Cam': [(r'^E2', 'E2')],
    'IMAX': [(r'.*', 'IMAX 胶片机')],
    'Beaumont': [(r'.*', 'Beaumont')],
    'Sigma': [(r'^fp', 'fp')],
    'AATON': [(r'^35-III', '35-III'), (r'^A-Minima', 'A-Minima'), (r'^Penelope', 'Penelope'),
              (r'^XTR', 'XTR'), (r'^Xtera', 'Xtera')],
}
def cam_line(brand, model):
    for pat, name in LINE_RULES.get(brand, []):
        if _re.match(pat, model or ''):
            return name
    return ((model or '').split(' ')[0]) or '其他'


pp_lens = json.load(open(BASE / 'lenses-proproduction.json'))['items']
pp_cam = json.load(open(BASE / 'cameras-proproduction.json'))['items']
os_cam = json.load(open(BASE / 'cameras-openspecs.json'))['cameras']

def norm(s):
    return re.sub(r'[^a-z0-9]', '', (s or '').lower())

def clean_model(m):
    """显示名：去掉电商型号后缀 (DC-...)"""
    return re.sub(r'\s*\(DC-[^)]*\)', '', m or '').strip()

def fix_model(brand, model):
    """Canon 命名统一成 EOS 前缀，避免 C50 / R1 与 EOS C50 / EOS R1 分裂成两个系列"""
    m = clean_model(model)
    if brand == 'Canon' and re.match(r'^(C\d|R\d)', m, flags=re.I) and not m.upper().startswith('EOS'):
        m = 'EOS ' + m
    return m

def ckey(brand, model):
    """跨库匹配键：忽略 EOS / LUMIX 前缀与 (DC-...) 后缀，避免同一台机器被算两次"""
    m = fix_model(brand, model)
    m = re.sub(r'^(EOS|LUMIX)\s+', '', m, flags=re.I)
    return norm(brand + ' ' + m)

# ---- 镜头 ----
lenses = []
for x in pp_lens:
    sp = {}
    for f, d in (x.get('specs') or {}).items():
        sp[f] = {k: d[k] for k in ('t', 'close_focus_m', 'weight_kg', 'front_mm',
                                   'length_mm', 'image_circle_mm') if d.get(k) is not None}
    lenses.append({
        'make': x.get('make'), 'series': x.get('series'),
        'mounts': x.get('mounts') or [], 'anamorphic': bool(x.get('anamorphic')),
        'squeeze': x.get('squeeze'), 'tags': (x.get('tags') or [])[:4],
        'focals': x.get('focals') or [], 'ap': x.get('apertures') or {},
        'sp': sp,
    })
lenses.sort(key=lambda l: ((l['make'] or ''), (l['series'] or '')))

# ---- 画幅门：常用标准门（mm），不拿机型的分辨率比例当门 ----
GATE_TABLE = [
    ('ARRI ALEXA 65', 54.12, 25.58),
    ('VistaVision / FF 3-perf', 36.00, 24.00),
    ('ARRI LF Open Gate', 36.70, 25.54),
    ('Full Frame 16:9', 36.00, 20.25),
    ('Super 35 (4-perf 全门)', 24.89, 18.66),
    ('Super 35 (3-perf)', 24.89, 13.86),
    ('Super 35 (2.39)', 24.89, 10.41),
    ('Canon APS-C', 22.30, 14.90),
    ('Nikon DX / APS-C', 23.50, 15.60),
    ('Micro Four Thirds', 17.30, 13.00),
    ('1 英寸', 13.20, 8.80),
    ('2/3 英寸', 9.60, 5.40),
    ('Super 16', 12.52, 7.41),
]
gates = [{'name': n, 'w': w, 'h': h} for n, w, h in sorted(GATE_TABLE, key=lambda t: (-t[1], -t[2]))]
for g in gates:
    g['diag'] = round((g['w'] ** 2 + g['h'] ** 2) ** 0.5, 2)

# ---- 品牌别名：两库写法不一致，先并到同一品牌 ----
BRAND_ALIAS = {
    'Blackmagic': 'Blackmagic Design',
    'Z Cam': 'Z CAM', 'Zcam': 'Z CAM',
    'SIGMA': 'SIGMA', 'Sigma': 'Sigma',
}
def fix_brand(b, is_lens=False):
    if is_lens:
        return BRAND_ALIAS.get(b, b) if b in ('SIGMA', 'Sigma') else b
    return BRAND_ALIAS.get(b, b)

# ---- 机身：OpenSpecs 为主，挂上 PP 的画幅门 ----
pp_by_key = {}
for c in pp_cam:
    pp_by_key[ckey(fix_brand(c.get('brand')), c.get('model'))] = c

cameras = []
for c in os_cam:
    s = c.get('sensor') or {}
    modes = []
    for m in c.get('modes') or []:
        modes.append({
            'mode': m.get('mode'), 'w': m.get('width'), 'h': m.get('height'),
            'codec': m.get('codec'), 'bit': m.get('bitDepth'), 'chroma': m.get('chroma'),
            'fps': m.get('maxFps'), 'mbps': m.get('mbps'),
            'byFps': m.get('mbpsByFps'), 'rates': m.get('rates'),
        })
    pp = pp_by_key.get(ckey(fix_brand(c.get('manufacturer')), c.get('model')))
    gts = []
    if pp:
        for r in pp.get('resolutions') or []:
            for g in r.get('gates') or []:
                gts.append({'res': r.get('resolution'), 'name': g.get('gate'),
                            'w': g.get('w'), 'h': g.get('h')})
    cameras.append({
        'id': c.get('id'), 'brand': fix_brand(c.get('manufacturer')), 'model': fix_model(fix_brand(c.get('manufacturer')), c.get('model')),
        'type': c.get('type'), 'year': c.get('releaseYear'),

        'sensor': {'f': s.get('format'), 'w': s.get('widthMm'), 'h': s.get('heightMm'),
                   'diag': s.get('diagonalMm')},
        'netflix': bool(c.get('netflixApproved')), 'maxFps': c.get('maxFps'),
        'modes': modes, 'gates': gts,
    })
    if 'sortYear' in c:
        cameras[-1]['sortYear'] = c['sortYear']
have = {ckey(c['brand'], c['model']) for c in cameras}
for c in pp_cam:  # PP 独有机身（老胶片机等），只给画幅门
    if ckey(c.get('brand'), c.get('model')) in have:
        continue
    gts = []
    for r in c.get('resolutions') or []:
        for g in r.get('gates') or []:
            gts.append({'res': r.get('resolution'), 'name': g.get('gate'),
                        'w': g.get('w'), 'h': g.get('h')})
    cameras.append({'id': 'pp-' + norm(c.get('model')), 'brand': fix_brand(c.get('brand')),
                    'model': fix_model(fix_brand(c.get('brand')), c.get('model')), 'type': None, 'year': None,
                    'sensor': {'f': None, 'w': None, 'h': None, 'diag': None},
                    'netflix': False, 'maxFps': None, 'modes': [], 'gates': gts})
for c in cameras:
    c['line'] = cam_line(c['brand'], c['model'])
cameras.sort(key=lambda c: ((c['brand'] or ''), (c['line'] or ''), (c['model'] or '')))

data = {'lenses': lenses, 'cameras': cameras, 'gates': gates,
        'meta': {'lensSeries': len(lenses),
                 'lensFocals': sum(len(l['focals']) for l in lenses),
                 'cameras': len(cameras), 'gates': len(gates)}}

# ---- 条目配图：img/<lens|cam>/<slug>.jpg 自动挂到条目（无文件则不加字段） ----
def uslug(s):
    return re.sub(r'[^a-z0-9]+', '-', (s or '').lower()).strip('-') or 'x'

def img_for(kind, make, name):
    d = BASE / 'img' / kind
    if not d.is_dir():
        return None
    base = uslug((make or '') + ' ' + (name or ''))
    for ext in ('.jpg', '.jpeg', '.png', '.webp'):
        if (d / (base + ext)).is_file():
            return f'img/{kind}/{base}{ext}'
    return None

for l in lenses:
    p = img_for('lens', l['make'], l['series'])
    if p:
        l['img'] = p
for c in cameras:
    p = img_for('cam', c['brand'], c['model'])
    if p:
        c['img'] = p
n_img = sum(1 for l in lenses if 'img' in l) + sum(1 for c in cameras if 'img' in c)

import os
TPL = os.environ.get('TPL', 'template.html')
OUT = os.environ.get('OUT', 'filmmaker-tools.html')
tpl = (BASE / TPL).read_text(encoding='utf-8')
payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
out = tpl.replace('/*__DATA__*/', payload)
path = BASE / OUT
path.write_text(out, encoding='utf-8')
print('items:', data['meta'], 'imgs:', n_img, 'size MB:', round(len(out.encode()) / 1048576, 2))
json.dump(data, open(BASE / 'merged.json', 'w'), ensure_ascii=False)
