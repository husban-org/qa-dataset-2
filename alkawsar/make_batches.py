#!/usr/bin/env python3
"""Split the deduped Al Kawsar Q&A into 10-question queue batches."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'alkawsar_deduped.json')
OUT = os.path.join(HERE, 'queue')
SIZE = 10


def main():
    rows = json.load(open(SRC, encoding='utf-8'))
    os.makedirs(OUT, exist_ok=True)
    used = set()
    for start in range(0, len(rows), SIZE):
        chunk = rows[start:start + SIZE]
        batch_no = start // SIZE + 1
        questions = []
        for r in chunk:
            m = re.search(r'/detail/(\d+)/', r.get('detail_url') or '')
            qid = int(m.group(1)) if m else None
            if qid is None or qid in used:
                qid = 900000 + len(used)
            used.add(qid)
            qtext = (r.get('question') or '').strip()
            first = re.split(r'[।?\n]', qtext)[0].strip()
            questions.append({
                'id': qid,
                'heading': first[:90],
                'question': qtext,
                'topics': [{'group': r.get('category_inferred') or 'সাধারণ'}],
                'source_quran_refs': [],
                'original_answer': (r.get('answer') or '').strip(),
                'year': r.get('year'),
                'month': r.get('month'),
            })
        path = os.path.join(OUT, f'batch_{batch_no:04d}.json')
        json.dump({'batch': batch_no, 'questions': questions}, open(path, 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
    print(f'wrote {(len(rows) + SIZE - 1) // SIZE} batches for {len(rows)} questions')


if __name__ == '__main__':
    main()
