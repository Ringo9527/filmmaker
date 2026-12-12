#!/usr/bin/env python3
"""用 ARRI 官方 Formats & Data Rate Calculator (FDRC) 的 bytes_per_frame
给 openspecs 的 ARRI 机身填每帧率官方码率 mbpsByFps。
数据源: afdc-data.js (tools.arri.com FDRC v2.6.4 内嵌数据, 2026-05-26 导出)。
"""
import json, re, pathlib

BASE = pathlib.Path(__file__).parent

s = (BASE / 'afdc-data.js').read_text()
fdrc = json.loads(s[s.index('{'): s.rindex('}') + 1])

CODEC_MAP = {  # FDRC codec id -> openspecs codec 名
    'arriraw': 'ARRIRAW',
    'pr422HQ': 'Apple ProRes 422 HQ',
    'pr422': 'Apple ProRes 422',
    'pr4444': 'Apple ProRes 4444',
    'pr4444XQ': 'Apple ProRes 4444 XQ',
}

# FDRC camera id -> openspecs 机型名（同名直接映射）
CAM_MAP = {
    'alexaClassic': 'ALEXA Classic', 'alexaXT': 'ALEXA XT', 'alexaSXT': 'ALEXA SXT',
    'alexaLF': 'ALEXA LF', 'mini': 'ALEXA Mini', 'miniLF': 'ALEXA Mini LF',
    'alexa35': 'ALEXA 35', 'alexa35xtreme': 'ALEXA 35 Xtreme',
    'alexa65': 'ALEXA 65', 'alexa265': 'ALEXA 265', 'amira': 'AMIRA',
}

# 收集 FDRC 每机身的 (codec名, recorded像素, bpf, max_fps_by_media)
def collect(cam_id):
    out = []
    rec = fdrc['recording_resolutions'].get(cam_id) or {}
    for codec_group, groups in rec.items():
        # prores 组内每个 format 的 bytes_per_frame 里已含各 codec 键
        def walk(node):
            if isinstance(node, dict):
                if 'bytes_per_frame' in node:
                    out.append(node)  # node 即 pixels dict
                    return
                for v in node.values():
                    walk(v)
        walk(groups)
    return out

def main():
    osd = json.load(open(BASE / 'cameras-openspecs.json'))
    filled = missing_after = 0
    for cam in osd['cameras']:
        if cam.get('manufacturer') != 'ARRI':
            continue
        model = cam['model']
        # SXT W 与 SXT 同传感器同模式；AMIRA Live 同 AMIRA
        fdrc_id = None
        for fid, mname in CAM_MAP.items():
            if model == mname:
                fdrc_id = fid
        if fdrc_id is None and model == 'ALEXA SXT W':
            fdrc_id = 'alexaSXT'
        if fdrc_id is None and model == 'AMIRA Live':
            fdrc_id = 'amira'
        if fdrc_id is None and model == 'ALEXA 35 Live':
            fdrc_id = 'alexa35'  # 同一 ALEV 4 传感器与模式，官方计算器仅按 ALEXA 35 收录
        if fdrc_id is None:
            continue
        formats = collect(fdrc_id)
        if not formats:
            print('!! no FDRC formats for', model)
            continue
        for m in cam.get('modes') or []:
            if 'ARRICORE' in str(m.get('codec', '')):
                continue  # FDRC 无 ARRICORE，保留原区间
            w, h = m.get('width'), m.get('height')
            if not w or not h:
                continue
            # 匹配 recorded_image（优先）或 file_container 同像素的格式
            bpf = None
            for f in formats:
                px = f  # node 即 pixels dict
                ri = px['recorded_image']
                fc = px['file_container']
                if (ri['pixel_h'], ri['pixel_v']) == (w, h) or (fc['pixel_h'], fc['pixel_v']) == (w, h):
                    key = 'arriraw' if m['codec'] == 'ARRIRAW' else \
                        {'Apple ProRes 422 HQ': 'pr422HQ', 'Apple ProRes 422': 'pr422',
                         'Apple ProRes 4444': 'pr4444', 'Apple ProRes 4444 XQ': 'pr4444XQ'}.get(m['codec'])
                    if key and f['bytes_per_frame'].get(key):
                        bpf = f['bytes_per_frame'][key]
                        break
            if bpf is None:
                continue
            rates = list(m.get('rates') or [])
            if m.get('maxFps') and m['maxFps'] not in rates:
                rates.append(m['maxFps'])  # RAW/帧内格式按帧大小线性，高速档也精确
            by = {}
            for fps in rates:
                mb = bpf * fps * 8 / 1e6
                by[str(fps)] = round(mb, 1)
            if by:
                m['mbpsByFps'] = by
                m['rateSource'] = 'ARRI Formats & Data Rate Calculator v2.6.4 (bytes_per_frame × fps)'
                filled += 1
    for cam in osd['cameras']:
        if cam.get('manufacturer') != 'ARRI':
            continue
        for m in cam.get('modes') or []:
            if not m.get('mbps') and not m.get('mbpsByFps'):
                missing_after += 1
    json.dump(osd, open(BASE / 'cameras-openspecs.json', 'w'), ensure_ascii=False)
    print('modes filled with official byFps:', filled, '| ARRI modes still without any rate:', missing_after)

if __name__ == '__main__':
    main()
