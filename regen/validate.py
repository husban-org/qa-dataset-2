#!/usr/bin/env python3
"""Validate regenerated records (JSONL batches).

Checks per record:
  - required fields, question starts with 'প্রশ্ন ১.' or 'প্রশ্ন ১।'
  - every ref exists in the Quran corpus
  - verse_list lines match refs (surah name + Bengali digits)
  - every [স:আ] bracket in teaching/app/note is a real verse
  - refs count 1..6, unique

Usage: python3 validate.py records/*.jsonl
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS = json.load(open(os.path.join(HERE, 'quran_corpus.json'), encoding='utf-8'))
VERSES = CORPUS['verses']

BN = str.maketrans('০১২৩৪৫৬৭৮৯', '0123456789')
BRACKET = re.compile(r'\[([০-৯0-9]+)\s*[:ঃ]\s*([০-৯0-9]+)(?:\s*-\s*([০-৯0-9]+))?\]')
REQUIRED = ['id', 'title', 'question', 'teaching', 'application', 'refs', 'verse_list', 'note']
KEPT_REQUIRED = REQUIRED + ['category']


def to_int(s):
    return int(s.translate(BN))


def checks(rec):
    errs = []
    status = rec.get('status', 'kept')
    if status in ('dropped', 'duplicate'):
        if not rec.get('reason'):
            errs.append('dropped/duplicate needs reason')
        return errs
    required = list(KEPT_REQUIRED)
    if rec.get('format') == 2:
        required += ['essence', 'reflection']
    for f in required:
        if not rec.get(f):
            errs.append(f'missing field: {f}')
    if rec.get('format') == 2:
        refl = rec.get('reflection') or []
        if not 2 <= len(refl) <= 3:
            errs.append(f'reflection count {len(refl)} not in 2..3')
        for q in refl:
            if not str(q).rstrip().endswith('?'):
                errs.append(f'reflection item does not end with ?: {str(q)[:40]}')
    if not (rec.get('question') or '').startswith(('প্রশ্ন ১.', 'প্রশ্ন ১।')):
        errs.append('question must start with "প্রশ্ন ১." or "প্রশ্ন ১।"')
    refs = rec.get('refs') or []
    if not 1 <= len(refs) <= 6:
        errs.append(f'refs count {len(refs)} not in 1..6')
    keys = [r.get('ref') for r in refs]
    if len(keys) != len(set(keys)):
        errs.append('duplicate refs')
    for r in refs:
        key = r.get('ref')
        if key not in VERSES:
            errs.append(f'ref not in corpus: {key}')
            continue
        if r.get('surah') != int(key.split(':')[0]):
            errs.append(f'surah mismatch in {key}')
    text = ' '.join(str(rec.get(f, '')) for f in ('teaching', 'application', 'note'))
    used = set()
    for m in BRACKET.finditer(text):
        s, a = to_int(m.group(1)), to_int(m.group(2))
        end = to_int(m.group(3)) if m.group(3) else a
        for ayah in range(a, end + 1):
            key = f'{s}:{ayah}'
            if key not in VERSES:
                errs.append(f'bracket ref invalid: {key}')
            used.add(key)
    missing = used - set(keys)
    if missing:
        errs.append(f'bracket refs not in refs list: {sorted(missing)}')
    # verse_list should mention every ref
    vl = rec.get('verse_list', '')
    for r in refs:
        s, a = r['ref'].split(':')
        bn_ref = str(s).translate(str.maketrans('0123456789', '০১২৩৪৫৬৭৮৯')) + ':' + str(a).translate(str.maketrans('0123456789', '০১২৩৪৫৬৭৮৯'))
        if bn_ref not in vl:
            errs.append(f'verse_list missing {bn_ref}')
    # no Latin words in the Bengali prose (category/id fields excluded)
    for f in ('title', 'question', 'teaching', 'application', 'note', 'verse_list'):
        m = re.search(r'[A-Za-z]{2,}', str(rec.get(f, '')))
        if m:
            errs.append(f'latin text in {f}: {m.group(0)}')
    return errs


def main(paths):
    total = bad = dropped = 0
    for p in paths:
        for i, line in enumerate(open(p, encoding='utf-8'), 1):
            line = line.strip()
            if not line:
                continue
            total += 1
            rec = json.loads(line)
            if rec.get('status') == 'dropped':
                dropped += 1
            errs = checks(rec)
            if errs:
                bad += 1
                print(f'{os.path.basename(p)}:{i} [{rec.get("id")}] ' + '; '.join(errs))
    print(f'\nchecked {total} records, {bad} with problems, {dropped} dropped')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:] or ['records']))
