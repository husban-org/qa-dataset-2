#!/usr/bin/env python3
"""Assemble the final combined dataset: regen records + Al Kawsar records.

Output:
  alkawsar/final/combined_dataset.jsonl   (one format-2 record per line)
  alkawsar/final/combined_dataset.json    (same records, JSON array + meta)
"""
import collections
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'final')


def norm(text):
    text = text or ''
    text = re.sub(r'প্রশ্ন\s*[০-৯0-9]+[\.।]?', ' ', text)
    text = re.sub(r'[^\u0980-\u09FF]+', '', text)
    return text.strip()


def tokens(text):
    return set(re.findall(r'[\u0980-\u09FF]{3,}', norm(text)))


def main():
    os.makedirs(OUT, exist_ok=True)
    regen = []
    for p in sorted(glob.glob('/home/shaan/qa-dataset-2/regen/records2/batch_*.jsonl')):
        regen.extend(json.loads(l) for l in open(p, encoding='utf-8'))
    alk = []
    for p in sorted(glob.glob(os.path.join(HERE, 'records', 'batch_*.jsonl'))):
        alk.extend(json.loads(l) for l in open(p, encoding='utf-8'))
    print('regen records:', len(regen), '| alkawsar records:', len(alk))

    all_recs = [dict(r, origin='qnadataset_v2') for r in regen] + [dict(r, origin='qnadataset_v1') for r in alk]

    # exact-normalized dedupe (keep the record with richer prose)
    def score(r):
        return sum(len(str(r.get(k) or '')) for k in ('teaching', 'application', 'note'))

    best = {}
    for r in all_recs:
        key = norm(r.get('question'))
        if key not in best or score(r) > score(best[key]):
            best[key] = r
    merged = list(best.values())

    # near-duplicate clustering
    df = collections.Counter()
    toks = [tokens(r.get('question')) for r in merged]
    for t in toks:
        for x in t:
            df[x] += 1
    inv = collections.defaultdict(list)
    for i, t in enumerate(toks):
        for x in sorted(t, key=lambda z: df[z])[:6]:
            inv[x].append(i)
    parent = list(range(len(merged)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for x, idxs in inv.items():
        if len(idxs) > 200:
            continue
        for i in range(len(idxs)):
            for j in range(i + 1, len(idxs)):
                a, b = idxs[i], idxs[j]
                ta, tb = toks[a], toks[b]
                if not ta or not tb:
                    continue
                if len(ta & tb) / len(ta | tb) >= 0.75:
                    ra, rb = find(a), find(b)
                    if ra != rb:
                        parent[rb] = ra
    groups = collections.defaultdict(list)
    for i in range(len(merged)):
        groups[find(i)].append(i)
    final = [max((merged[i] for i in g), key=score) for g in groups.values()]

    # stable order: by origin then id
    final.sort(key=lambda r: (r.get('origin') != 'qnadataset_v1', str(r.get('id'))))
    with open(os.path.join(OUT, 'combined_dataset.jsonl'), 'w', encoding='utf-8') as f:
        for r in final:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    meta = {
        'name': 'Combined Quran-only Q&A dataset',
        'language': 'bn',
        'regen_records': len(regen),
        'alkawsar_records': len(alk),
        'combined_after_dedupe': len(final),
        'sources': ['qnadataset_v2: qa-dataset-2 regen (361 batches)', 'qnadataset_v1: Al Kawsar Q&A 2007-2026, rewritten'],
    }
    json.dump({'meta': meta, 'records': final}, open(os.path.join(OUT, 'combined_dataset.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('final combined:', len(final))


if __name__ == '__main__':
    main()
