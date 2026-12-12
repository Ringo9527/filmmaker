#!/usr/bin/env python3
"""把 Cooke AP3（1.5x 变形宽银幕 FF 无反定焦）追加进 lenses-proproduction.json。"""
import json, os, pathlib, shutil

BASE = os.environ.get('FILMMAKER_LENSES', str(pathlib.Path(__file__).resolve().parent / 'lenses-proproduction.json'))
shutil.copy(BASE, BASE + '.bak-ap3')

d = json.load(open(BASE))
assert not any(i['series'] == 'AP3 FF' for i in d['items']), 'AP3 FF 已存在，拒绝重复入库'

entry = {
    "make": "Cooke",
    "series": "AP3 FF",
    "focals": ["35mm", "50mm", "85mm"],
    "mounts": ["E", "RF", "L", "M"],
    "anamorphic": True,
    "squeeze": 1.5,
    "tags": ["Anamorphic", "2020s", "High"],
    "source": "https://cookeoptics.com/wp-content/uploads/2026/05/COOKE_AP3_Specification_042826.pdf",
    "source_kind": "manufacturer",
    "apertures": {"35mm": 2.4, "50mm": 2.4, "85mm": 2.4},
    "specs": {
        "35mm": {"t": [2.4, 16], "close_focus_m": 0.5, "weight_kg": 1.279,
                 "front_mm": 87, "length_mm": 153, "image_circle_mm": 43.3},
        "50mm": {"t": [2.4, 16], "close_focus_m": 0.6, "weight_kg": 1.177,
                 "front_mm": 87, "length_mm": 142, "image_circle_mm": 43.3},
        "85mm": {"t": [2.4, 16], "close_focus_m": 0.9, "weight_kg": 1.410,
                 "front_mm": 87, "length_mm": 159, "image_circle_mm": 43.3}
    }
}
d['items'].append(entry)
d['count'] = len(d['items'])
d['updated'] = '2026-12-11'
json.dump(d, open(BASE, 'w'), ensure_ascii=False, indent=1)
print('ok, count =', d['count'])
