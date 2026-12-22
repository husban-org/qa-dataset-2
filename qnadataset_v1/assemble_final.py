#!/usr/bin/env python3
"""Assemble the final combined dataset: qnav1 records + regen records.

Also:
- canonicalises category ids,
- fixes the question prefix to the Bengali danda,
- varies the repeated boilerplate sentences,
- builds the Arabic+Bengali ayah index and the app category map.

Output (qnadataset_v1/final/):
  combined_dataset.jsonl / .json, ayah_index.json, app_category_map.json
"""
import collections
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'final')
QURAN_DIR = '/home/shaan/Projects/husban-private/quran/60d0194731042b0b'

# ---- category canonicalisation -------------------------------------------------
CAT_MAP = {
    'd-salah': 'd-salat', 'd-prayer': 'd-salat', 'd-night-prayer': 'd-salat',
    'd-masjid': 'd-salat', 'n-neglect-prayer': 'd-salat',
    'd-taharah': 'd-purification', 'd-taharat': 'd-purification', 'n-menstruation': 'd-purification',
    'd-fasting': 'd-ramadan', 'd-sawm': 'd-ramadan', 'd-siyam': 'd-ramadan',
    'd-sadaqah': 'd-charity', 'd-feeding': 'd-charity', 'n-charity-harm': 'd-charity', 'd-waqf': 'd-charity',
    'd-sanctuary': 'd-hajj', 'n-obstruct-worship': 'd-hajj',
    'd-sacrifice': 'd-qurbani',
    'n-marriage-limits': 'd-marriage',
    'd-women': 'd-family', 'd-widow': 'd-family', 'd-nursing': 'd-family', 'd-kin': 'd-family',
    'd-parents': 'd-family', 'd-orphans': 'd-family', 'd-neighbours': 'd-family',
    'd-talaq': 'd-divorce', 'n-divorce-harm': 'd-divorce',
    'd-mirath': 'd-inheritance', 'd-bequest': 'd-inheritance',
    'd-jinaza': 'd-janazah', 'd-jinazah': 'd-janazah',
    'd-graves': 'd-akhirah', 'd-qabr': 'd-akhirah',
    'd-faith': 'd-aqidah', 'd-worship': 'd-aqidah', 'd-bidah': 'd-aqidah',
    'n-idols-divination': 'd-aqidah', 'n-magic': 'd-aqidah', 'n-fabricate-law': 'd-aqidah',
    'n-religious-compulsion': 'd-aqidah', 'n-hypocrisy': 'd-aqidah', 'd-waswasa': 'd-aqidah',
    'n-shirk': 'd-tawhid',
    'd-dhikr': 'd-quran', 'd-hadith': 'd-quran',
    'd-speech': 'd-adab', 'n-lying': 'd-adab', 'n-backbiting': 'd-adab', 'n-mockery': 'd-adab',
    'n-suspicion-spying': 'd-adab', 'd-greeting': 'd-adab', 'd-assemblies': 'd-adab',
    'd-permission': 'd-adab', 'd-invitation': 'd-adab', 'n-arrogance': 'd-adab',
    'd-humility': 'd-adab', 'n-envy': 'd-adab', 'd-prophet-etiquette': 'd-adab',
    'd-prophet-household': 'd-adab', 'n-desire-rule': 'd-adab', 'n-unfounded-claims': 'd-adab',
    'd-ilm': 'd-knowledge', 'd-verify': 'd-knowledge', 'd-history': 'd-knowledge',
    'd-sirah': 'd-knowledge', 'd-migration': 'd-history',
    'd-dawa': 'd-dawah',
    'd-muamalat': 'd-trade', 'd-contracts': 'd-trade', 'd-debt': 'd-trade',
    'n-fraud-measure': 'd-trade', 'n-unjust-wealth': 'd-trade', 'n-hoarding': 'd-trade',
    'n-gambling': 'd-trade', 'd-rizq': 'd-trade',
    'n-riba': 'd-riba',
    'd-trusts': 'd-amanah', 'd-trust': 'd-amanah', 'd-testimony': 'd-amanah',
    'd-financial-guardianship': 'd-amanah', 'n-betrayal': 'd-amanah',
    'd-oath': 'd-oaths',
    'n-forbidden-food': 'd-food', 'n-intoxicants': 'd-food', 'n-waste': 'd-food',
    'd-halal': 'd-halal-haram', 'd-halal-earnings': 'd-halal-haram',
    'd-modesty': 'd-hijab',
    'n-self-killing': 'd-health',
    'd-islaah': 'd-islah', 'd-reconciliation': 'd-islah', 'd-forgiveness': 'd-islah',
    'd-patience': 'd-islah', 'd-fitna': 'd-islah', 'd-vulnerable': 'd-islah',
    'n-division': 'd-islah', 'd-tazkiyah': 'd-islah',
    'd-shura': 'd-leadership', 'd-consultation': 'd-leadership',
    'd-qisas': 'd-justice', 'd-jinayat': 'd-justice', 'n-theft': 'd-justice',
    'n-aggression': 'd-justice', 'n-unlawful-killing': 'd-justice', 'n-lineage': 'd-justice',
    'd-sexual-offence': 'd-justice', 'n-sexual-coercion': 'd-justice', 'n-zina': 'd-justice',
    'n-slander-chastity': 'd-justice', 'd-theft-justice': 'd-justice', 'n-infanticide': 'd-justice',
    'n-orphan-property': 'd-justice', 'd-accidental-killing': 'd-justice', 'd-julm': 'd-justice',
    'd-settlement-rights': 'd-justice', 'd-emancipation': 'd-justice', 'n-bribery': 'd-justice',
    'd-defence': 'd-defense', 'd-jihad': 'd-defense',
    'd-repentance': 'd-tawbah',
    'd-direction': 'd-guidance',
    'd-blessing': 'd-gratitude', 'd-remember-blessings': 'd-gratitude',
}
GENERIC = ('d-ibadah', 'd-worship', 'd-masjid')
KEYWORD_CAT = [
    ('কুরবান', 'd-qurbani'), ('ইতিকাফ', 'd-salat'), ('মসজিদ', 'd-salat'),
    ('সালাত', 'd-salat'), ('নামাজ', 'd-salat'), ('দুআ', 'd-dua'), ('যাকাত', 'd-zakat'),
    ('হজ্জ', 'd-hajj'), ('সুদ', 'd-riba'),
]

APP_CAT = {
    'd-salat': 'prayer', 'd-purification': 'purity', 'd-ramadan': 'fasting',
    'd-zakat': 'zakat', 'd-charity': 'zakat', 'd-hajj': 'hajj', 'd-qurbani': 'hajj',
    'd-marriage': 'marriage', 'd-divorce': 'divorce', 'd-family': 'kinship',
    'd-inheritance': 'inheritance', 'd-janazah': 'mortality', 'd-akhirah': 'mortality',
    'd-aqidah': 'belief', 'd-tawhid': 'belief', 'd-quran': 'quran', 'd-dua': 'quran',
    'd-adab': 'speech', 'd-knowledge': 'learning', 'd-dawah': 'learning',
    'd-trade': 'transactions', 'd-riba': 'debt', 'd-amanah': 'promises',
    'd-oaths': 'promises', 'd-nadhr': 'promises', 'd-food': 'halal',
    'd-halal-haram': 'halal', 'd-hijab': 'dress', 'd-health': 'health',
    'd-islah': 'hope', 'd-leadership': 'leadership', 'd-justice': 'justice',
    'd-defense': 'peace', 'd-tawbah': 'hope', 'd-history': 'learning',
    'd-waswasa': 'emotions', 'd-guidance': 'trust', 'd-patience': 'hope',
    'd-gratitude': 'gratitude', 'd-taqwa': 'belief',
}

# ---- boilerplate variation -----------------------------------------------------
S1 = 'প্রচলিত আমল কুরআনের অন্য আয়াতের সাথে সাংঘর্ষিক না হলে করা যেতে পারে।'
S2 = ('আল্লাহ যতটুকু প্রয়োজন ততটুকুই উল্লেখ করেছেন; বাকি বিষয় হয় আমাদের ইতিমধ্যে জানা, '
      'নয়তো আল্লাহ অন্য ভাবে জানিয়ে দিয়েছেন।')
S3 = ('এখানে কুরআন নমনীয়তা দিয়েছে: যা বিস্তারিত বলা হয়নি, মানুষ তা তার বিবেক-বুদ্ধি এবং '
      'কুরআনের অন্য আয়াতের আলোকে বুঝে আমল করবে।')
S4 = ('এই বিষয়ে যারা কুরআন সম্পর্কে খুব ভালো জানেন তাদের সাথে আলোচনা করতে পারেন '
      'বা তাদের পরামর্শ গ্রহণ করতে পারেন।')

VARY = {
    S1: [
        'যে আমল ইতিমধ্যে চলে আসছে, তা কুরআনের অন্য আয়াতের সঙ্গে বিরোধ না করলে চালিয়ে যাওয়া যায়।',
        'প্রচলিত প্রথা কুরআনের কোনো আয়াতের বিরোধিতা না করলে তা পালন করা যেতে পারে।',
        'কোনো আমল কুরআনের অন্যান্য নির্দেশের সাথে সাংঘর্ষিক না হলে সেটি করা যায়।',
        'চালু থাকা রীতি কুরআনের অন্য আয়াতের পরিপন্থী না হলে রাখা যেতে পারে।',
        'কুরআনের অন্য আয়াতের সাথে বিরোধ না থাকলেই প্রচলিত রীতি অনুসারে করা যায়।',
    ],
    S2: [
        'আল্লাহ ততটুকুই বলেছেন যতটুকু প্রয়োজন; বাকিটা হয় আমরা আগে থেকেই জানি, নয়তো তিনি অন্যভাবে জানিয়ে দিয়েছেন।',
        'প্রয়োজনীয় অংশটুকুই আল্লাহ কুরআনে দিয়েছেন; বাকি বিষয় হয় আমাদের জানা, নয়তো অন্যতর খবরে পৌঁছে দেওয়া হয়েছে।',
        'যা দরকার, আল্লাহ তা বলে দিয়েছেন; বাকি বিষয় হয় আগে থেকে আমাদের জানা, নয়তো তিনি অন্যভাবে জানিয়েছেন।',
        'আল্লাহ প্রয়োজনীয়টুকুই উল্লেখ করেছেন; বাকিটা হয় আমাদের জানা, নয়তো তাঁরই অন্য কোনোভাবে জানানো।',
        'প্রয়োজন যতটুকু, আল্লাহ ততটুকুই বলেছেন; বাকিটা হয় আমাদের জানা, নয়তো তিনি অন্য পথে জানিয়েছেন।',
    ],
    S3: [
        'এই জায়গায় কুরআন ছাড় দিয়েছে: বিস্তারিত না-বলা বিষয় মানুষ তার বুদ্ধি ও কুরআনের অন্য আয়াত মিলিয়ে বুঝে নেবে।',
        'কুরআন এখানে নমনীয়: যা বিস্তারিত নেই, তা বিবেক ও অন্যান্য আয়াতের আলোকে বুঝে পালন করতে হবে।',
        'এ বিষয়ে কুরআন বাধা দেয়নি: সূক্ষ্ম অংশটি মানুষ বিবেক-বুদ্ধি ও কুরআনের অন্য আয়াত দিয়ে বুঝে নেবে।',
        'কুরআন এখানে সুযোগ রেখেছে: না-বলা অংশটি বিবেক ও অন্যান্য আয়াতের আলোকে নির্ধারিত হবে।',
        'এখানে কুরআন কঠোর হয়নি: যা বলা হয়নি, তা মানুষ তার বুদ্ধি ও কুরআনের আলোকে বুঝবে।',
    ],
    S4: [
        'এ বিষয়ে কুরআন ভালোভাবে জানেন এমন কারও সাথে কথা বলতে পারেন, তাঁর মতামত নিতে পারেন।',
        'কুরআনে পণ্ডিত কারও সঙ্গে আলোচনা করলে সূক্ষ্ম বিষয়টি স্পষ্ট হবে।',
        'গভীরভাবে কুরআন জানেন এমন কারও পরামর্শ নেওয়া এই বিষয়ে সহায়ক হবে।',
        'এই সূক্ষ্ম বিষয়ে যাঁরা কুরআন ভালো জানেন, তাঁদের সঙ্গে আলোচনা করতে পারেন।',
        'কুরআন-বিশেষজ্ঞ কারও সঙ্গে এ নিয়ে কথা বলে আপনি আরও পরিষ্কার ধারণা পাবেন।',
        'বিশদটা বুঝতে কুরআন ভালো জানেন এমন কারও সাথে পরামর্শ করতে পারেন।',
    ],
}


def normalize_category(rec):
    cat = rec.get('category')
    if cat in GENERIC:
        text = (rec.get('title') or '') + ' ' + (rec.get('question') or '')
        for kw, target in KEYWORD_CAT:
            if kw in text:
                return target
        return 'd-aqidah' if cat != 'd-masjid' else 'd-salat'
    if not cat:
        return 'd-quran'
    return CAT_MAP.get(cat, cat)


def vary(text, i):
    for orig, variants in VARY.items():
        if orig in text:
            text = text.replace(orig, variants[i % len(variants)])
    return text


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
    print('regen records:', len(regen), '| qnav1 records:', len(alk))

    all_recs = ([dict(r, origin='qnadataset_v2') for r in regen]
                + [dict(r, origin='qnadataset_v1') for r in alk])
    for r in all_recs:
        r['category'] = normalize_category(r)
        if isinstance(r.get('question'), str):
            r['question'] = re.sub(r'^প্রশ্ন\s*১[\.।]\s*', 'প্রশ্ন ১। ', r['question'])

    def score(r):
        return sum(len(str(r.get(k) or '')) for k in ('teaching', 'application', 'note'))

    best = {}
    for r in all_recs:
        key = norm(r.get('question'))
        if key not in best or score(r) > score(best[key]):
            best[key] = r
    merged = list(best.values())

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
    final.sort(key=lambda r: (r.get('origin') != 'qnadataset_v1', str(r.get('id'))))

    for i, r in enumerate(final):
        for k in ('essence', 'teaching', 'application', 'note'):
            if isinstance(r.get(k), str):
                r[k] = vary(r[k], i)
        if isinstance(r.get('reflection'), list):
            r['reflection'] = [vary(x, i) if isinstance(x, str) else x for x in r['reflection']]

    with open(os.path.join(OUT, 'combined_dataset.jsonl'), 'w', encoding='utf-8') as f:
        for r in final:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')

    # Arabic + Bengali ayah index for every ref used
    corpus = json.load(open('/home/shaan/qa-dataset-2/regen/quran_corpus.json', encoding='utf-8'))['verses']
    surah_cache = {}

    def arabic(s, a):
        if s not in surah_cache:
            path = os.path.join(QURAN_DIR, f'{s}.json')
            surah_cache[s] = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else None
        data = surah_cache[s]
        if not data or a - 1 >= len(data['x']):
            return ''
        return data['x'][a - 1]

    used = sorted({ref['ref'] for r in final for ref in r.get('refs', []) if ref.get('ref')})
    ayah_index = {}
    for key in used:
        s, a = (int(p) for p in key.split(':'))
        ayah_index[key] = {
            's': s, 'n': a, 'sn': corpus[key]['sn'],
            'ar': arabic(s, a), 'bn': corpus[key]['bn'],
        }
    json.dump(ayah_index, open(os.path.join(OUT, 'ayah_index.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=0)

    cats = sorted({r.get('category') for r in final if r.get('category')})
    json.dump({c: APP_CAT.get(c, 'other') for c in cats},
              open(os.path.join(OUT, 'app_category_map.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    meta = {
        'name': 'Combined Quran-only Q&A dataset',
        'language': 'bn',
        'qnadataset_v1_records': len(alk),
        'qnadataset_v2_records': len(regen),
        'combined_after_dedupe': len(final),
        'distinct_categories': len(cats),
        'unique_ayahs_indexed': len(ayah_index),
        'sources': ['qnadataset_v2: qa-dataset-2 regen (361 batches)', 'qnadataset_v1: 5210 records, rewritten'],
    }
    json.dump({'meta': meta, 'records': final},
              open(os.path.join(OUT, 'combined_dataset.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('final combined:', len(final), '| categories:', len(cats), '| ayahs indexed:', len(ayah_index))


if __name__ == '__main__':
    main()
