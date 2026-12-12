#!/usr/bin/env python3
"""把 CameraKit / LensKit 解包数据里的「现库缺项」补进源 JSON。
只补缺：不覆盖现库已有值；机身码率按政策留空（无官方值→模板隐藏）。"""
import json, re, collections

CAM = json.load(open('/tmp/grayhour_extract/cameras.json'))
LENS = json.load(open('/tmp/grayhour_extract/lenses.json'))
OS = json.load(open('cameras-openspecs.json'))
PP = json.load(open('cameras-proproduction.json'))
LP = json.load(open('lenses-proproduction.json'))

PH = {'Placeholder', 'Standard Sensor', 'N/A', 'n/a'}
APP_URL = "https://apps.apple.com/app/camerakit-camera-tools/id890528993"
LENS_URL = "https://apps.apple.com/app/lenskit/id1058656173"
STAMP = "2026-12-13"

def norm(s):
    s = ''.join(c for c in __import__('unicodedata').normalize('NFD', s or '') if __import__('unicodedata').category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]', '', s.lower())
BRAND_ALIAS = {'Blackmagic': 'Blackmagic Design', 'Z Cam': 'Z CAM', 'Zcam': 'Z CAM', 'Red': 'RED', 'Arri': 'ARRI', 'Fuji': 'Fujifilm'}
def fb(b): return BRAND_ALIAS.get(b, b)
def clean_model(m):
    return re.sub(r'\s*\((DC-[^)]*)\)$', '', (m or '').strip())
def ckey(b, m):
    m = clean_model(m)
    m = re.sub(r'^(EOS|LUMIX)\s+', '', m, flags=re.I)
    return norm(fb(b) + ' ' + m)
def lkey(make, series):
    se = re.sub(r'\s*\((?:rehoused?|R$|GL Optics[^)]*|TLS[^)]*|Zer[øo] ?Optik[^)]*|Whitepoint[^)]*|Zero Optik[^)]*|P\+S Technik[^)]*)\)', '', series or '', flags=re.I)
    return norm((make or '') + ' ' + se)

os_by = {ckey(c['manufacturer'], c['model']): c for c in OS['cameras']}
pp_by = {ckey(c['brand'], c['model']) for c in PP['items']}

TYPE = {'Cine': 'digital_cinema', 'Stills': 'mirrorless', 'Film': 'film', 'Drones': 'digital_cinema',
        'Phones': 'compact', 'Action Cameras': 'action', 'Broadcast / ENG': 'broadcast',
        'High Speed Cameras': 'digital_cinema', 'Camcorder': 'compact'}
RATE = {'24p': 24, '23.98p': 23.976, '25p': 25, '29.97p': 29.97, '30p': 30, '50p': 50,
        '59.94p': 59.94, '60p': 60, '100p': 100, '120p': 120, '119.88p': 119.88,
        '96p': 96, '72p': 72, '48p': 48, '240p': 240, '200p': 200, '300p': 300,
        '400p': 400, '480p': 480, '600p': 600, '1000p': 1000}
MOUNT = [(r'^Arri PL$', 'PL'), (r'^PL$', 'PL'), (r'^PL Mount$', 'PL'), (r'^LPL', 'LPL'),
         (r'^Canon EF|^EF$', 'EF'), (r'^Canon RF|^RF$', 'RF'), (r'^Sony E|^E$', 'E'),
         (r'^Nikon Z|^Z$', 'Z'), (r'^Nikon F|^F$', 'F'), (r'^Leica L|^L$', 'L'),
         (r'^Leica M|^M$', 'M'), (r'^MFT|^M43|^Micro Four', 'MFT'), (r'^PV', 'PV'),
         (r'^B4', 'B4'), (r'^C Mount', 'C')]
def mnt(v):
    for pat, code in MOUNT:
        if re.match(pat, v or '', flags=re.I):
            return code
    return v

def slug(s):
    s = ''.join(c for c in __import__('unicodedata').normalize('NFD', s or '') if __import__('unicodedata').category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', '_', s.lower()).strip('_')

skipped, added_cam, added_gate, conflicts_skipped = [], [], [], []
for c in CAM:
    if c.get('manufacturer') in PH:
        continue
    key = ckey(c['manufacturer'], c.get('name'))
    if key in os_by:
        conflicts_skipped.append(f"{c['manufacturer']} {c.get('name')}")
        continue
    ss = [x for x in (c.get('sensorSizeFull') or []) if x.get('width') and x.get('height')]
    if not c.get('formats'):
        skipped.append(f"{c['manufacturer']} {c.get('name')}")
        continue
    brand = fb(c['manufacturer'])
    model = c.get('name') or c.get('shortName')
    ss_sorted = sorted(ss, key=lambda x: -x['width'])
    W = ss_sorted[0]['width'] if ss_sorted else None
    H = ss_sorted[0]['height'] if ss_sorted else None
    modes, rates_all = [], set()
    for f in c['formats']:
        codec = (f.get('name') or '').strip()
        if not codec or codec in PH:
            continue
        bit = None
        for b in (f.get('bitDepth') or []):
            m = re.search(r'(\d+)\s*-?\s*bit', str(b), flags=re.I)
            if m: bit = int(m.group(1)); break
        for co in (f.get('calcOptions') or []):
            rates = [RATE[r] for r in (co.get('frameRates') or []) if r in RATE]
            fx = max(rates) if rates else None
            for res in (co.get('resolutions') or []):
                if not (res.get('width') and res.get('height')):
                    continue
                modes.append({'mode': res.get('name') or co.get('name'), 'width': res['width'],
                              'height': res['height'], 'codec': codec, 'bitDepth': bit,
                              'chroma': None, 'maxFps': fx, 'mbps': None,
                              'rates': sorted(rates) if rates else None})
                rates_all |= set(rates)
    src = [{'title': 'CameraKit v6.14 内置规格表（GrayHour，本地解包提取）',
            'publisher': 'GrayHour / App Store', 'url': APP_URL, 'accessed': STAMP}]
    if (c.get('bnhURL') or '').startswith('http'):
        src.append({'title': f"{brand} {model} — B&H 商品页（CameraKit 内置）",
                    'publisher': 'B&H Photo', 'url': c['bnhURL'], 'accessed': None})
    sid = slug(f"{brand} {model}")
    n = 2
    while sid in {x['id'] for x in OS['cameras']}:
        sid = f"{slug(brand+' '+model)}_{n}"; n += 1
    OS['cameras'].append({
        'id': sid, 'manufacturer': brand, 'model': model, 'name': f"{brand} {model}",
        'type': TYPE.get(c.get('filterCameraClass'), None),
        'releaseYear': c.get('yearReleased') or None,
        'status': None,
        'sensor': {'format': c.get('sensorSize') or None, 'widthMm': round(W, 2) if W else None,
                   'heightMm': round(H, 2) if H else None,
                   'diagonalMm': round((W ** 2 + H ** 2) ** 0.5, 2) if (W and H) else None,
                   'photosites': None, 'pixelEm': None, 'readout': (c.get('shutter') or [None])[0]},
        'colorScience': None,
        'maxFps': max(rates_all) if rates_all else None,
        'netflixApproved': (c.get('netflixCompatibility') or '').lower() in ('great', 'good'),
        'lastVerified': STAMP, 'sources': src,
        'modes': modes, 'sortYear': None,
        'manualEntry': None, 'manualEntryNote': None,
        'videoRecording': {'media': c.get('mediaTypes') or [], 'power_w': c.get('power') or None,
                           'weight_kg': c.get('weight') or None,
                           'lensMount': [mnt(m) for m in (c.get('lensMount') or [])],
                           'internalND': c.get('internalND') or [],
                           'ibis': bool(c.get('ibis')),
                           'dynamicRange': c.get('dynamicRange') or None,
                           'nativeISO': c.get('nativeISO') or [],
                           'outputs': c.get('videoOuputs') or [],
                           'audio': c.get('audio') or [],
                           'about': c.get('about') or None},
    })
    added_cam.append(f"{brand} {model}")
    # 画幅门（供镜头覆盖/门对照）：取该机所有 sensorSizes
    seen, gates = set(), []
    for x in ss_sorted:
        nm = x.get('name') or 'sensor'
        if (nm, x['width']) in seen: continue
        seen.add((nm, x['width']))
        gates.append({'gate': nm, 'w': round(x['width'], 2), 'h': round(x['height'], 2)})
    if key not in pp_by:
        PP['items'].append({'brand': brand, 'model': model, 'source': APP_URL,
                            'source_kind': 'app-extract', 'resolutions': [{'resolution': 'SENSOR', 'gates': gates}]})
        added_gate.append(f"{brand} {model}")

# ---------- 镜头 ----------
lp_by = {lkey(x['make'], x['series']): x for x in LP['items']}
YEAR_ERA = lambda y: (f"{y//10*10}s" if isinstance(y, int) and y >= 1950 else None)
added_lens, lens_focal_fill, lens_skipped = [], [], []

def focal_name(e):
    w = e.get('wideFocal'); l = e.get('longFocal')
    if not w: return None
    return f"{w:g}-{l:g}mm" if l and l != w else f"{w:g}mm"

def ap_val(e, t):
    w = e.get('wideFocal'); l = e.get('longFocal')
    if l and w and l != w:
        return [t, t, w, l]
    return t
def spec_of(e):
    sp = {}
    if e.get('maxAperture'):
        m = re.match(r'^T\s*([\d.]+)', str(e['maxAperture']))
        if m: sp['t'] = [float(m.group(1))]
    for ak, dk in [('minimumFocusDistance', 'close_focus_m'), ('weight', 'weight_kg'),
                   ('frontDiameter', 'front_mm'), ('length', 'length_mm')]:
        if isinstance(e.get(ak), (int, float)) and e[ak]:
            sp[dk] = e[ak]
    ic = e.get('imageCircle')
    if isinstance(ic, (int, float)) and ic:
        sp['image_circle_mm'] = ic
    return sp

merged = {}
for l in LENS:
    key = lkey(l.get('manufacturer'), l.get('name'))
    if key in merged:
        merged[key]['lenses'].extend(l.get('lenses') or [])
        if l.get('about') and not merged[key].get('about'): merged[key]['about'] = l['about']
    else:
        merged[key] = dict(l, lenses=list(l.get('lenses') or []))
LENS = list(merged.values())
for l in LENS:
    mk = l.get('manufacturer'); se = l.get('name')
    key = lkey(mk, se)
    entries = [e for e in (l.get('lenses') or []) if focal_name(e)]
    ck = set()
    uniq = []
    for e in entries:
        fn = focal_name(e)
        if fn in ck: continue
        ck.add(fn); uniq.append(e)
    entries = uniq
    if not entries:
        lens_skipped.append(f"{mk} {se}"); continue
    if key in lp_by:   # 系列已存在 → 只补缺的焦段/T
        tgt = lp_by[key]
        have = set(tgt.get('focals') or [])
        for e in entries:
            fn = focal_name(e)
            if fn in have: continue
            tgt.setdefault('focals', []).append(fn)
            sp = spec_of(e)
            if sp: tgt.setdefault('specs', {})[fn] = sp
            if sp.get('t'): tgt.setdefault('apertures', {})[fn] = ap_val(e, sp['t'][0])
            have.add(fn)
            lens_focal_fill.append(f"{mk} {se} +{fn}")
        continue
    focals, specs, aps = [], {}, {}
    anam = any(e.get('anamorphic') for e in entries)
    sq = None
    for e in entries:
        fn = focal_name(e); focals.append(fn)
        sp = spec_of(e)
        if sp: specs[fn] = sp
        if sp.get('t'): aps[fn] = ap_val(e, sp['t'][0])
        if anam:
            for s in (e.get('anamorphicSqueezeFactors') or []):
                if s and s != 1: sq = s; break
    yr = next((e.get('year') for e in entries if isinstance(e.get('year'), int) and e['year']), None)
    tags = ['Anamorphic' if anam else 'Spherical']
    era = YEAR_ERA(yr)
    if era: tags.append(era)
    ext = []
    for e in entries:
        if (e.get('bnhURL') or '').startswith('http'):
            ext.append({'title': f"{mk} {se} — B&H 商品页", 'publisher': 'B&H Photo',
                        'url': e['bnhURL'], 'accessed': None})
    LP['items'].append({
        'make': mk, 'series': se, 'focals': focals,
        'mounts': sorted({mnt(m) for e in entries for m in (e.get('lensMounts') or [])}),
        'anamorphic': anam, 'squeeze': sq, 'tags': tags[:4],
        'source': LENS_URL, 'source_kind': 'app-extract',
        'extra_sources': ext[:3],
        'apertures': aps, 'specs': specs,
    })
    added_lens.append(f"{mk} {se}")

# ---------- 去重：同机不同写法 / 产品线合计 ----------
def mm(c, m):
    return (str(c.get('manufacturer')), str(c.get('model'))) == m
def find(m):
    return next((c for c in OS['cameras'] if mm(c, m)), None)
# 1) 同一台机器：把 app 的模式并进现库条目
for appm, dbm in [(('RED', 'Scarlet (Dragon)'), ('RED', 'SCARLET DRAGON')),
                  (('Sony', 'a1'), ('Sony', 'Alpha 1')),
                  (('Sony', 'a9 III'), ('Sony', 'Alpha 9 III')),
                  (('Sony', 'a7 IV'), ('Sony', 'Alpha 7 IV')),
                  (('Kinefinity', 'Mavo S35'), ('Kinefinity', 'MAVO'))]:
    a, d = find(appm), find(dbm)
    if a and d:
        seen = {(m.get('mode'), m.get('width'), m.get('height'), m.get('codec')) for m in d['modes']}
        for m in a['modes']:
            if (m.get('mode'), m.get('width'), m.get('height'), m.get('codec')) not in seen:
                d['modes'].append(m)
        d['sources'] = (d.get('sources') or []) + [x for x in a['sources'] if 'CameraKit' in x['title']]
        OS['cameras'].remove(a)
        for it in list(PP['items']):
            if it['brand'] == appm[0] and it['model'] == appm[1]:
                PP['items'].remove(it); break
        if f"{appm[0]} {appm[1]}" in added_cam: added_cam.remove(f"{appm[0]} {appm[1]}")
# 2) 产品线合计（app 一条覆盖多款）：改名区分，避免与具体型号同号
for appm, newname in [(('Blackmagic Design', 'Ursa Cine'), 'URSA Cine（全系合计）'),
                      (('Blackmagic Design', 'Pyxis'), 'PYXIS（全系合计）'),
                      (('DJI', 'Ronin 4D'), 'Ronin 4D（全系合计）')]:
    c = find(appm)
    if c:
        old = c['model']
        c['model'] = newname
        c['status'] = '产品线合计条目（CameraKit 原表按系列汇总，含多个机型/画幅）'
        for it in PP['items']:
            if it['brand'] == appm[0] and it['model'] == old:
                it['model'] = newname; break
# 3) 清掉与本库机身重复的 PP 空壳（只挂画幅门、0 模式的 stub；品牌写法不一致导致未被 build 去重）
for x in PP['items']:
    x['brand'] = fb(x.get('brand'))
pp_stub_dropped = 0
OS['count'] = len(OS['cameras']); PP['count'] = len(PP['items']); LP['count'] = len(LP['items'])
json.dump(OS, open('cameras-openspecs.json', 'w'), ensure_ascii=False, indent=1)
json.dump(PP, open('cameras-proproduction.json', 'w'), ensure_ascii=False, indent=1)
json.dump(LP, open('lenses-proproduction.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps({'cam_added': len(added_cam), 'gates_added': len(added_gate),
                  'cam_skipped_empty': len(skipped), 'lens_series_added': len(added_lens),
                  'lens_focal_filled': len(lens_focal_fill),
                  'lens_skipped_nofocal': len(lens_skipped), 'pp_stub_dropped': pp_stub_dropped}, ensure_ascii=False))
print('SKIPPED CAM:', skipped[:20])
print('SKIPPED LENS:', lens_skipped[:10])
