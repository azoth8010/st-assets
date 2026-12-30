#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Transcode local original images for 《赛博武侠》 (cyberwuxia) to WebP
and generate cards/cyberwuxia/manifest.json with SHA-256 & byte lengths."""

import hashlib
import json
import os
import sys
from PIL import Image

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLKIT_ROOT = os.path.dirname(REPO_ROOT)
WORKSPACE_ROOT = os.path.dirname(TOOLKIT_ROOT)

PROJECT_DIR = os.path.join(WORKSPACE_ROOT, '02-Projects', '赛博武侠')
SRC_DIR = os.path.join(PROJECT_DIR, 'image')

OUT_DIR = os.path.join(REPO_ROOT, 'cards', 'cyberwuxia')
FILES_DIR = os.path.join(OUT_DIR, 'files')
MANIFEST_OUT = os.path.join(OUT_DIR, 'manifest.json')


def apply_gamma_above(im, threshold, gamma):
    """Lift dark ink tones above threshold with LUT while preserving pure blacks."""
    lut = []
    for v in range(256):
        if v <= threshold:
            lut.append(v)
        else:
            nv = int(round(((v / 255.0) ** gamma) * 255.0))
            lut.append(max(0, min(255, nv)))
    return im.point(lut * 3)


def save_webp_bytes(im, dst_path, quality=82):
    im.save(dst_path, 'WEBP', quality=quality, method=6)
    with open(dst_path, 'rb') as f:
        raw = f.read()
    return len(raw), hashlib.sha256(raw).hexdigest()


def build():
    os.makedirs(FILES_DIR, exist_ok=True)
    for old in os.listdir(FILES_DIR):
        fp = os.path.join(FILES_DIR, old)
        if os.path.isfile(fp):
            os.remove(fp)

    records = []

    def add(out_name, group, im, quality):
        dst_path = os.path.join(FILES_DIR, out_name)
        sz, sha = save_webp_bytes(im, dst_path, quality=quality)
        records.append({
            'file': out_name,
            'bytes': sz,
            'sha256': sha,
            'group': group,
        })
        print(f'  [{group}] {out_name}: {sz / 1024:.2f} KB ({sz:,} bytes), {im.width}x{im.height}, q={quality}')

    # 1. 10-city world map (keep native 1420x1108)
    map_src = os.path.join(SRC_DIR, 'map.png')
    if not os.path.isfile(map_src):
        raise FileNotFoundError(f'Missing source map: {map_src}')
    with Image.open(map_src) as im:
        rgb = im.convert('RGB')
        add('world-map.webp', 'core', rgb, quality=84)

    # 2. Male ink-wash silhouette (480x640, gamma 0.72 for v > 18)
    male_src = os.path.join(SRC_DIR, 'silhouette-male.png')
    if not os.path.isfile(male_src):
        raise FileNotFoundError(f'Missing male silhouette: {male_src}')
    with Image.open(male_src) as im:
        rgb = im.convert('RGB').resize((480, 640), Image.Resampling.LANCZOS)
        rgb = apply_gamma_above(rgb, threshold=18, gamma=0.72)
        add('silhouette-male.webp', 'core', rgb, quality=82)

    # 3. Female ink-wash silhouette (composite RGBA onto (7, 10, 13), 480x640, gamma 0.76 for v > 14)
    female_src = os.path.join(SRC_DIR, 'silhouette-female.png')
    if not os.path.isfile(female_src):
        raise FileNotFoundError(f'Missing female silhouette: {female_src}')
    with Image.open(female_src) as im:
        rgba = im.convert('RGBA')
        bg = Image.new('RGBA', rgba.size, (7, 10, 13, 255))
        comp = Image.alpha_composite(bg, rgba).convert('RGB')
        comp = comp.resize((480, 640), Image.Resampling.LANCZOS)
        comp = apply_gamma_above(comp, threshold=14, gamma=0.76)
        add('silhouette-female.webp', 'core', comp, quality=82)

    records.sort(key=lambda r: (r['group'], r['file']))
    total_bytes = sum(r['bytes'] for r in records)
    manifest = {
        'schema': 1,
        'repo': 'azoth8010/st-assets',
        'card': 'cyberwuxia',
        'version': '1.0.0',
        'count': len(records),
        'totalBytes': total_bytes,
        'files': records,
    }
    with open(MANIFEST_OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write('\n')

    print(f'Transcoded {len(records)} WebP files, total {total_bytes / 1024:.2f} KB ({total_bytes:,} bytes)')
    return 0


if __name__ == '__main__':
    sys.exit(build())
