#!/usr/bin/env python3
"""Dedupe Al Kawsar Q&A and merge it with the regen dataset.

Output: alkawsar/alkawsar_deduped.json, alkawsar/combined_unique.jsonl
"""
import json
import re
import glob
import collections

SRC = '/home/shaan/Projects/quran-data/datasets/alkawsar-qna/alkawsar_qna_2007_2026_dataset.json'
REGEN = '/home/shaan/qa-dataset-2/regen/records2/batch_*.jsonl'
OUT_A = '/home/shaan/qa-dataset-2/qnadataset_v1/alkawsar_deduped.json'
OUT_C = '/home/shaan/qa-dataset-2/qnadataset_v1/combined_unique.jsonl'


def norm(text):
    text = text or ''
    text = re.sub(r'প্রশ্ন\s*[০-৯0-9]+[\.।]?', ' ', text)
    text = re.sub(r'আসসালামু\s*আলাইকুম.*?রাহমাতুল্লাহ', ' ', text, flags=re.S)
    text = re.sub(r'[^\u0980-\u09FF]+', '', text)
    return text.strip()


def tokens(text):
    return set(re.findall(r'[\u0980-\u09FF]{3,}', text))


def cluster(items, text_of, threshold=0.6):
    """Greedy near-duplicate clustering with an inverted index on rare tokens."""
    docs = []
    df = collections.Counter()
    toks = []
    for it in items:
        t = tokens(norm(text_of(it)))
        toks.append(t)
        for x in t:
            df[x] += 1
    inv = collections.defaultdict(list)
    for i, t in enumerate(toks):
        rare = sorted(t, key=lambda x: df[x])[:6]
        for x in rare:
            inv[x].append(i)
    parent = list(range(len(items)))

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
                jac = len(ta & tb) / len(ta | tb)
                if jac >= threshold:
                    ra, rb = find(a), find(b)
                    if ra != rb:
                        parent[rb] = ra
    groups = collections.defaultdict(list)
    for i in range(len(items)):
        groups[find(i)].append(i)
    return list(groups.values())


def best_of(group, items, score):
    return max((items[i] for i in group), key=score)


def main():
    rows = json.load(open(SRC, encoding='utf-8'))
    groups = cluster(rows, lambda r: r['question'])
    deduped = []
    for g in groups:
        r = best_of(g, rows, lambda x: (len(x['answer'] or ''), x['year']))
        r = dict(r)
        r['merged_from'] = len(g)
        deduped.append(r)
    deduped.sort(key=lambda r: (r['year'], r['month'], int(re.sub(r'[^0-9]', '', (r['q_no'] or '0').translate(str.maketrans('০১২৩৪৫৬৭৮৯', '0123456789'))) or 0)))
    json.dump(deduped, open(OUT_A, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'alkawsar: {len(rows)} -> {len(deduped)} unique')

    regen = []
    for p in sorted(glob.glob(REGEN)):
        for line in open(p, encoding='utf-8'):
            regen.append(json.loads(line))
    alk_items = [{'kind': 'alkawsar', 'text': r['question'], 'data': r} for r in deduped]
    reg_items = [{'kind': 'regen', 'text': r.get('question', ''), 'data': r} for r in regen]
    all_items = alk_items + reg_items
    groups = cluster(all_items, lambda x: x['text'], threshold=0.7)
    combined = []
    for g in groups:
        it = best_of(g, all_items, lambda x: len(str(x['data'].get('application', '')) + str(x['data'].get('answer', ''))))
        rec = {'source': it['kind'], 'members': len(g), 'record': it['data']}
        combined.append(rec)
    with open(OUT_C, 'w', encoding='utf-8') as f:
        for rec in combined:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    counts = collections.Counter(r['source'] for r in combined)
    print('combined unique:', len(combined), dict(counts))


if __name__ == '__main__':
    main()
