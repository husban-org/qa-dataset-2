#!/usr/bin/env python3
"""Convert the combined dataset into the Husban app's masail-qa.json + masail-meta.json."""
import json
import re
from pathlib import Path

HOME = Path('/home/shaan')
SRC = HOME / 'qa-dataset-2' / 'qnadataset_v1' / 'final' / 'combined_dataset.jsonl'
APP_MAP = HOME / 'qa-dataset-2' / 'qnadataset_v1' / 'final' / 'app_category_map.json'
CORPUS = json.loads((HOME / 'qa-dataset-2' / 'regen' / 'quran_corpus.json').read_text(encoding='utf-8'))['verses']
SRC_APP = HOME / 'quran-life-preview-source' / 'remodel'
CATS = json.loads((SRC_APP / 'categories.json').read_text(encoding='utf-8'))
PARENTS = json.loads((SRC_APP / 'parents.json').read_text(encoding='utf-8'))
PARENT_BN = {p['key']: p['bn'] for p in PARENTS}
APP_CAT = json.loads(APP_MAP.read_text(encoding='utf-8'))
OUT_QA = HOME / 'Projects' / 'husban-private' / 'masail-qa.json'
OUT_META = HOME / 'Projects' / 'husban-private' / 'masail-meta.json'
VERSION = '1.63.110'
BN = str.maketrans('0123456789', '০১২৩৪৫৬৭৮৯')


def bn(v):
    return str(v).translate(BN)


def main():
    items = []
    used_cats = set()
    for line in SRC.open(encoding='utf-8'):
        r = json.loads(line)
        if r.get('status') != 'kept':
            continue
        cat = APP_CAT.get(r.get('category'), 'other')
        q = re.sub(r'^প্রশ্ন\s*১[\.।]\s*', '', r.get('question') or '').strip()
        if not q.endswith('?'):
            q += '?'
        refs = []
        for ref in r.get('refs', []):
            s = ref['surah']
            ayahs = ref['ayahs']
            sn = CORPUS[ref['ref']]['sn']
            label = f"সূরা {sn} {bn(s)}:{bn(ayahs[0])}"
            if len(ayahs) > 1:
                label += f"-{bn(ayahs[-1])}"
            refs.append({'l': label, 'k': [f'{s}:{a}' for a in ayahs]})
        guidance = ' '.join(x for x in ((r.get('teaching') or '').strip(),
                                       (r.get('application') or '').strip()) if x)
        items.append({
            'id': len(items),
            'cat': cat,
            'topic': (r.get('title') or q[:80]).strip(),
            'summary': q,
            'terms': '',
            'guidance': guidance,
            'notes': r.get('note') or '',
            'refs': refs,
        })
        used_cats.add(cat)
    cat_by_key = {c['key']: c for c in CATS}
    cats = {k: {'bn': cat_by_key[k]['bn'], 'parentBn': PARENT_BN[cat_by_key[k]['parent']]}
            for k in sorted(used_cats)}
    qa = {'v': 1, 'count': len(items), 'cats': cats, 'items': items}
    json.dump(qa, OUT_QA.open('w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    meta = {
        'totalQuestions': len(items),
        'availableQuestions': len(items),
        'version': VERSION,
        'updatedAt': '2026-12-22',
        'note': 'totalQuestions ডেটাসেটের মোট রেকর্ড; availableQuestions অ্যাপে পাওয়া প্রশ্নসংখ্যা।',
    }
    json.dump(meta, OUT_META.open('w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('wrote', OUT_QA, len(items), 'items;', len(cats), 'cats')


if __name__ == '__main__':
    main()
