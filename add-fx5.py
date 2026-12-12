#!/usr/bin/env python3
"""向两个数据源 append 一条 Sony FX5（手工录入，官方来源），不改动任何现有条目。"""
import json, os, math, pathlib

BASE = pathlib.Path(os.environ.get('FILMMAKER_DATA', pathlib.Path(__file__).resolve().parent))
TODAY = '2026-12-06'

def mode(name, container, w, h, aspect, codec, bit, chroma, maxFps, mbps=None, mbpsByFps=None, rates=None, note=None):
    return {
        'mode': name, 'container': container, 'width': w, 'height': h,
        'areaMm': None, 'aspect': aspect, 'codec': codec, 'bitDepth': bit,
        'chroma': chroma, 'maxFps': maxFps, 'slowQuick': None, 'sqMaxFps': None,
        'fpsByMedia': None, 'overdriveFpsByMedia': None,
        'mbps': mbps, 'mbpsScalesWithFps': None, 'licensed': False, 'licenses': None,
        'highSpeedLicenseAboveFps': None,
        'rates': rates or [23.976, 24, 25, 29.97, 50, 59.94],
        'mbpsByFps': mbpsByFps, 'note': note,
    }

SI_FPS = {'23.976': 240, '24': 240, '25': 250, '29.97': 300, '50': 500, '59.94': 600}
SI_RATES = [23.976, 24, 25, 29.97, 50, 59.94]
SI_NOTE = 'XAVC S-I 4K/UHD 码率按项目帧率固定：240/240/250/300/500/600 Mb/s（Netflix FX5 指南）。24.00p 无 UHD XAVC S-I，需用 DCI 4K 或 X-OCN。'
XOCN_NOTE = '5K OG 59.94 码率为 Catalyst Browse 实测：LT 1800 / C1 1600 / C2 1100 Mb/s（tecstaff.jp 实机评测）。其余模式码率官方未公布，留空。'

modes = []
# X-OCN LT/C1/C2 × FF 5K 3:2 / 17:9 / 16:9 / FFc 3.8K 16:9
og = [(4992, 3328, '3:2', 'FF 5K 3:2', 59.94), (4992, 2632, '17:9', 'FF 5K 17:9', 59.94),
      (4992, 2808, '16:9', 'FF 5K 16:9', 59.94), (3840, 2160, '16:9', 'FFc 3.8K 16:9', 120.0)]
for w, h, asp, nm, fps in og:
    for tag, codec, m in (('LT', 'X-OCN-LT', 1800), ('C1', 'X-OCN-C1', 1600), ('C2', 'X-OCN-C2', 1100)):
        mm = mode(f'X-OCN {tag} {nm}', 'MP4', w, h, asp, codec, 16, 'raw', fps,
                  mbps=[m, m] if nm == 'FF 5K 3:2' else None,
                  rates=[23.976, 24, 25, 29.97, 50, 59.94] if fps == 59.94 else [23.976, 24, 25, 29.97, 50, 59.94, 100, 119.88],
                  note=XOCN_NOTE if nm == 'FF 5K 3:2' else ('5K120/4K240p 为固件 V2.0（计划 2027-08 后）新增；' if fps > 60 else None))
        modes.append(mm)

# XAVC S-I：DCI4K / QFHD / HD / S35 3.2K
modes += [
    mode('XAVC S-I DCI4K', 'MP4', 4096, 2160, '17:9', 'XAVC S-I', 10, '4:2:2', 59.94,
         mbps=[240, 600], mbpsByFps=SI_FPS, rates=SI_RATES, note=SI_NOTE + ' 由 FF 5K 17:9 模式记录 4096×2160。'),
    mode('XAVC S-I QFHD', 'MP4', 3840, 2160, '16:9', 'XAVC S-I', 10, '4:2:2', 59.94,
         mbps=[240, 600], mbpsByFps=SI_FPS, rates=SI_RATES, note=SI_NOTE + ' 由 FF 5K 16:9 模式记录 3840×2160。'),
    mode('XAVC S-I HD', 'MP4', 1920, 1080, '16:9', 'XAVC S-I', 10, '4:2:2', 59.94,
         mbps=[89, 223], mbpsByFps={'23.976': 89, '25': 112, '29.97': 111, '50': 223, '59.94': 222}, note=None),
    mode('XAVC S-I S35 3.2K', 'MP4', 3264, 1836, '16:9', 'XAVC S-I', 10, '4:2:2', 59.94,
         note='Super 35 模式（23.5×13.2 mm）；该档码率官方未逐档公布。'),
]
# XAVC LongGOP：HS-L422 / HS-L420 / S-L422 / S-L420（QFHD 120p / HD 240p）
for codec, mb in (('XAVC HS-L422', 280), ('XAVC HS-L420', 200), ('XAVC S-L422', 280), ('XAVC S-L420', 200)):
    modes.append(mode(f'{codec} QFHD', 'MP4', 3840, 2160, '16:9', codec, 10 if '422' in codec else 8,
                      '4:2:2' if '422' in codec else '4:2:0', 119.88, mbps=[mb, mb],
                      rates=[23.976, 24, 25, 29.97, 50, 59.94, 100, 119.88],
                      note='最高码率值取自 Luminxel 数据库（Sony 官方文件整理，35/25 MB/s @119.88p）。'))
for codec, mb, fps in (('XAVC S-L422', 50, 240.0), ('XAVC S-L420', 100, 240.0)):
    modes.append(mode(f'{codec} HD', 'MP4', 1920, 1080, '16:9', codec, 10 if '422' in codec else 8,
                      '4:2:2' if '422' in codec else '4:2:0', fps, mbps=[mb, mb],
                      rates=[23.976, 24, 25, 29.97, 50, 59.94, 100, 119.88, 200, 240],
                      note='HD 240p 档码率取自 Luminxel 数据库（Sony 官方文件整理）。'))

fx5_os = {
    'id': 'sony_fx5',
    'manufacturer': 'Sony',
    'model': 'FX5',
    'name': 'Sony FX5 (ILME-FX5/ILME-FX5B)',
    'type': 'digital_cinema',
    'releaseYear': 2026,
    'sortYear': None,  # 不参与年份排序（避免把 Sony 顶到第一）
    'status': 'current',
    'sensor': {
        'format': 'Full Frame (Exmor RS stacked CMOS)',
        'widthMm': 35.9, 'heightMm': 24.0,
        'diagonalMm': round(math.hypot(35.9, 24.0), 2),
        'photosites': [4992, 3328],
        'pixelPitchUm': round(35.9 / 4992 * 1000, 2),
        'readout': 'stacked (BIONZ XR2)',
    },
    'colorScience': {
        'logCurve': 'S-Log3', 'gamut': 'S-Gamut3.Cine', 'nativeColorSpace': None,
        'pipeline': None, 'encodings': [], 'byCodec': [],
    },
    'slowAndQuick': [
        {'codec': 'X-OCN', 'resolution': 'FFc 3.8K 16:9 (3840 x 2160)', 'range': 'up to 120 fps (C2)', 'note': '5K 120p 与 4K 240p 为固件 V2.0（计划 2027-08 后）。'},
        {'codec': 'XAVC S-L', 'resolution': '1920 x 1080 HD', 'range': 'up to 240 fps', 'note': None},
    ],
    'maxFps': 120.0,
    'netflixApproved': True,
    'lastVerified': TODAY,
    'sources': [
        {'title': 'ILME-FX5 Specifications | Sony USA', 'publisher': 'Sony', 'url': 'https://www.sony.com/electronics/support/camcorders-and-video-cameras-interchangeable-lens-camcorders/ilme-fx5/specifications', 'accessed': TODAY},
        {'title': 'Recording Formats FX5 (poster) | Sony Professional', 'publisher': 'Sony', 'url': 'https://pro.sony/s3/2026/09/04120058/CF18-FX5-Recording-Poster_VER_7.pdf', 'accessed': TODAY},
        {'title': 'ILME-FX5/ILME-FX5B Help Guide — X-OCN / HDMI RAW (imager modes & effective picture sizes)', 'publisher': 'Sony', 'url': 'https://helpguide.sony.net/ilc/2630/v1/en/contents/basic_action.html', 'accessed': TODAY},
        {'title': 'ILME-FX5 | Cinema Line full-frame camera | Sony Pro', 'publisher': 'Sony', 'url': 'https://pro.sony/ue_US/products/handheld-camcorders/ilme-fx5', 'accessed': TODAY},
        {'title': 'Sony FX5 Now Netflix Approved — CineD', 'publisher': 'CineD', 'url': 'https://www.cined.com/sony-fx5-now-netflix-approved-recommended-settings-dual-gain-limits-and-the-super-35-catch', 'accessed': TODAY},
        {'title': 'Sony FX5 Hands-on Review（Catalyst Browse 实测码率）— tecstaff.jp', 'publisher': 'Sony Shop Techstaff', 'url': 'https://tecstaff.jp/sony-fx5-hands-on-review.html', 'accessed': TODAY},
        {'title': 'Sony FX5 Specs: Sensor, Data Rates and Cards — Luminxel', 'publisher': 'Luminxel', 'url': 'https://luminxel.com/camera-specs/sony-fx5', 'accessed': TODAY},
    ],
    'modes': modes,
    'url': 'https://www.openspecs.video/cameras/sony_fx5',
    'timecode': {'tcIn': True, 'tcOut': True, 'genlock': False, 'clockDrift': None},
    'manualEntry': True,
    'manualEntryNote': 'OpenSpecs.Video / ProProduction 截至 2026-12-06 均未收录 FX5（2026-07 发布）。本条目为手工录入，字段结构同 OpenSpecs schema；X-OCN 各模式逐档码率官方未公布，仅 5K OG 有实测值。',
}

# ---- 1) OpenSpecs JSON：append ----
osp = BASE / 'cameras-openspecs.json'
d = json.load(open(osp))
assert not any(c['id'] == 'sony_fx5' for c in d['cameras'])
d['cameras'].append(fx5_os)
d['count'] = len(d['cameras'])
json.dump(d, open(osp, 'w'), ensure_ascii=False, indent=1)
print('openspecs:', d['count'], 'cameras')

# ---- 2) ProProduction JSON：append 画幅门条目 ----
ppp = BASE / 'cameras-proproduction.json'
d2 = json.load(open(ppp))
assert not any(c.get('model') == 'FX5' for c in d2['items'])
fx5_pp = {
    'brand': 'Sony', 'model': 'FX5',
    'resolutions': [
        {'resolution': '5K 3:2 Open Gate', 'gates': [{'gate': 'FF 5K 3:2', 'w': 35.9, 'h': 24.0}]},
        {'resolution': '5K 17:9', 'gates': [{'gate': 'FF 5K 17:9', 'w': 35.9, 'h': 19.0}]},
        {'resolution': '5K 16:9', 'gates': [{'gate': 'FF 5K 16:9', 'w': 35.9, 'h': 20.2}]},
        {'resolution': '4.5K 16:9', 'gates': [{'gate': 'FFc 4.5K 16:9', 'w': 32.7, 'h': 18.4}]},
        {'resolution': '4.5K 17:9', 'gates': [{'gate': 'FFc 4.5K 17:9', 'w': 32.8, 'h': 17.3}]},
        {'resolution': '3.8K 16:9', 'gates': [{'gate': 'FFc 3.8K 16:9', 'w': 27.6, 'h': 15.6}]},
        {'resolution': 'S35 3.2K', 'gates': [{'gate': 'S35 3.2K 16:9', 'w': 23.5, 'h': 13.2}]},
    ],
    'manualEntry': True,
    'source': 'Sony Recording Formats FX5 poster + Help Guide（手工录入）',
}
d2['items'].append(fx5_pp)
d2['count'] = len(d2['items'])
json.dump(d2, open(ppp, 'w'), ensure_ascii=False, indent=1)
print('proproduction:', d2['count'], 'cameras')
