#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify all cards/*/manifest.json entries (exists, bytes, sha256, count, totalBytes)
and enforce the <45 MB total repository asset budget for jsDelivr compatibility."""

import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARDS_DIR = os.path.join(ROOT, 'cards')
MAX_TOTAL_BYTES = 45 * 1024 * 1024
SOFT_CARD_BYTES = 15 * 1024 * 1024
MAX_FILE_BYTES = 20 * 1024 * 1024


def main():
    if not os.path.isdir(CARDS_DIR):
        print('ERROR: missing cards/ directory')
        return 1

    card_ids = sorted(
        d for d in os.listdir(CARDS_DIR)
        if os.path.isdir(os.path.join(CARDS_DIR, d))
    )
    if not card_ids:
        print('ERROR: no card directories found under cards/')
        return 1

    grand_total = 0
    errors = []

    for cid in card_ids:
        cdir = os.path.join(CARDS_DIR, cid)
        mf_path = os.path.join(cdir, 'manifest.json')
        fdir = os.path.join(cdir, 'files')
        if not os.path.isfile(mf_path):
            errors.append(f'{cid}: missing manifest.json')
            continue
        if not os.path.isdir(fdir):
            errors.append(f'{cid}: missing files/ directory')
            continue

        mf = json.load(open(mf_path, encoding='utf-8'))
        if mf.get('schema') != 1:
            errors.append(f'{cid}: unsupported schema {mf.get("schema")!r}')
        if mf.get('card') != cid:
            errors.append(f'{cid}: card field mismatch ({mf.get("card")!r})')
        files = mf.get('files')
        if not isinstance(files, list) or not files:
            errors.append(f'{cid}: files must be a non-empty list')
            continue

        listed = set()
        card_total = 0
        for item in files:
            fn = item.get('file')
            if not fn or '/' in fn or '\\' in fn:
                errors.append(f'{cid}: invalid filename {fn!r}')
                continue
            if fn in listed:
                errors.append(f'{cid}: duplicate filename {fn}')
                continue
            listed.add(fn)
            fp = os.path.join(fdir, fn)
            if not os.path.isfile(fp):
                errors.append(f'{cid}: missing file {fn}')
                continue
            raw = open(fp, 'rb').read()
            sz = len(raw)
            sha = hashlib.sha256(raw).hexdigest()
            if sz > MAX_FILE_BYTES:
                errors.append(f'{cid}: {fn} exceeds 20 MB ({sz} B)')
            if sz != item.get('bytes'):
                errors.append(f'{cid}: {fn} bytes mismatch (manifest={item.get("bytes")}, actual={sz})')
            if sha != str(item.get('sha256', '')).lower():
                errors.append(f'{cid}: {fn} sha256 mismatch')
            card_total += sz

        actual_files = {f for f in os.listdir(fdir) if os.path.isfile(os.path.join(fdir, f))}
        extra = sorted(actual_files - listed)
        if extra:
            errors.append(f'{cid}: unlisted files in files/: {extra[:10]}')

        if mf.get('count') != len(files):
            errors.append(f'{cid}: count mismatch (manifest={mf.get("count")}, actual={len(files)})')
        if mf.get('totalBytes') != card_total:
            errors.append(f'{cid}: totalBytes mismatch (manifest={mf.get("totalBytes")}, actual={card_total})')

        grand_total += card_total
        print(f'[ok] {cid}: {len(files)} files, {card_total / 1024 / 1024:.2f} MB')
        if card_total > SOFT_CARD_BYTES:
            print(f'[warn] {cid}: {card_total / 1024 / 1024:.2f} MB exceeds 15.00 MB soft per-card quota')

    if grand_total >= MAX_TOTAL_BYTES:
        errors.append(f'total repo assets {grand_total / 1024 / 1024:.2f} MB >= 45 MB limit')

    print(f'[total] {grand_total / 1024 / 1024:.2f} MB / 45.00 MB limit')
    if errors:
        for e in errors:
            print('ERROR:', e)
        return 1
    print('All manifests verified.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
