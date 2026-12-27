#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Transcode all 110 local original images for 《迷宫饭》 (manfan) to WebP
and generate cards/manfan/manifest.json with SHA-256 & byte lengths."""

import hashlib
import json
import os
import sys
from PIL import Image

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLKIT_ROOT = os.path.dirname(REPO_ROOT)
WORKSPACE_ROOT = os.path.dirname(TOOLKIT_ROOT)

PROJECT_DIR = os.path.join(WORKSPACE_ROOT, '02-Projects', '迷宫饭')
SRC_DIR = os.path.join(PROJECT_DIR, '图')
COMP_DIR = os.path.join(PROJECT_DIR, '压缩图')
FE_MANIFEST = os.path.join(TOOLKIT_ROOT, 'st-frontend', 'cards', 'manfan', 'assets', 'manifest.json')

OUT_DIR = os.path.join(REPO_ROOT, 'cards', 'manfan')
FILES_DIR = os.path.join(OUT_DIR, 'files')
MANIFEST_OUT = os.path.join(OUT_DIR, 'manifest.json')

BG_STEMS = [
    'bg-island', 'bg-b1', 'bg-b2', 'bg-b3', 'bg-b4',
    'bg-b5', 'bg-b6', 'bg-b7', 'bg-b8', 'bg-golden',
]


def find_source(stem, search_dirs):
    for d in search_dirs:
        if not os.path.isdir(d):
            continue
        for ext in ('.png', '.jpg', '.jpeg', '.webp'):
            p = os.path.join(d, stem + ext)
            if os.path.isfile(p):
                return p
    raise FileNotFoundError(f'Missing local source image for {stem!r} in {search_dirs}')


def save_webp(src_path, dst_path, quality=82, resize_to=None, max_width=None, keep_alpha=False):
    with Image.open(src_path) as im:
        has_alpha = keep_alpha and im.mode in ('RGBA', 'LA', 'PA')
        im = im.convert('RGBA' if has_alpha else 'RGB')
        if resize_to is not None:
            im = im.resize(resize_to, Image.Resampling.LANCZOS)
        elif max_width is not None and im.width > max_width:
            new_h = max(1, round(im.height * max_width / im.width))
            im = im.resize((max_width, new_h), Image.Resampling.LANCZOS)
        im.save(dst_path, 'WEBP', quality=quality, method=6)
    raw = open(dst_path, 'rb').read()
    return len(raw), hashlib.sha256(raw).hexdigest()


def build(quality=82, thumb_quality=80, portrait_max_w=None, bg_max_w=None, cg_max_w=None):
    mf = json.load(open(FE_MANIFEST, encoding='utf-8'))
    portraits = sorted(mf['portrait'].keys())
    cgs = sorted(mf['cg'].keys())

    os.makedirs(FILES_DIR, exist_ok=True)
    # Clean stale outputs so manifest and files/ always stay exact
    for old in os.listdir(FILES_DIR):
        fp = os.path.join(FILES_DIR, old)
        if os.path.isfile(fp):
            os.remove(fp)

    records = []

    def add(out_name, src_path, group, **kw):
        dst_path = os.path.join(FILES_DIR, out_name)
        sz, sha = save_webp(src_path, dst_path, **kw)
        records.append({
            'file': out_name,
            'bytes': sz,
            'sha256': sha,
            'group': group,
        })

    # 1. Core maps (2)
    add('world-s.webp', find_source('world', [SRC_DIR]), 'core', quality=quality, resize_to=(1158, 869))
    add('maze-s.webp', find_source('maze', [SRC_DIR]), 'core', quality=quality, resize_to=(1280, 1920))

    # 2. Core scene backgrounds (10)
    for stem in BG_STEMS:
        add(stem + '.webp', find_source(stem, [SRC_DIR, COMP_DIR]), 'core', quality=quality, max_width=bg_max_w)

    # 3. Portraits (46)
    for slug in portraits:
        add(slug + '.webp', find_source(slug, [SRC_DIR]), 'portraits', quality=quality, max_width=portrait_max_w, keep_alpha=True)

    # 4. Dish CGs (26) + thumbnails (26)
    for slug in cgs:
        src = find_source(slug, [SRC_DIR])
        add(slug + '.webp', src, 'cg', quality=quality, max_width=cg_max_w)
        add(slug + '-s.webp', src, 'cg_thumb', quality=thumb_quality, max_width=320)

    records.sort(key=lambda r: (r['group'], r['file']))
    total_bytes = sum(r['bytes'] for r in records)
    manifest = {
        'schema': 1,
        'repo': 'azoth8010/st-assets',
        'card': 'manfan',
        'version': '1.1.0',
        'count': len(records),
        'totalBytes': total_bytes,
        'files': records,
    }
    with open(MANIFEST_OUT, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write('\n')

    by_group = {}
    for r in records:
        cnt, b = by_group.get(r['group'], (0, 0))
        by_group[r['group']] = (cnt + 1, b + r['bytes'])
    print(f'Transcoded {len(records)} WebP files, total {total_bytes / 1024 / 1024:.2f} MB ({total_bytes:,} bytes)')
    for g, (cnt, b) in sorted(by_group.items()):
        print(f'  {g:<10}: {cnt:>2} files, {b / 1024 / 1024:.2f} MB')


if __name__ == '__main__':
    q = int(os.environ.get('WEBP_QUALITY', '82'))
    tq = int(os.environ.get('WEBP_THUMB_QUALITY', '80'))
    pw = int(os.environ['PORTRAIT_MAX_W']) if os.environ.get('PORTRAIT_MAX_W') else None
    bw = int(os.environ['BG_MAX_W']) if os.environ.get('BG_MAX_W') else None
    cw = int(os.environ['CG_MAX_W']) if os.environ.get('CG_MAX_W') else None
    build(quality=q, thumb_quality=tq, portrait_max_w=pw, bg_max_w=bw, cg_max_w=cw)
