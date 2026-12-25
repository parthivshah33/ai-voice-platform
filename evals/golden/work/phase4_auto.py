# Phase 4 automated checks: R2, R4, E1, E2, E4, E8, H2, H6.
import json, re, collections
import numpy as np
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

pages = {}
for l in open('/workspace/zerodha_rag/inputs/zerodha_crawled_pages.jsonl'):
    p = json.loads(l); pages[p['url']] = p

def norm(s):
    s = s.lower(); s = re.sub(r'[*_#>]', '', s); return re.sub(r'\s+', ' ', s).strip()

def toks(s):
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", s.lower())

STOP = set(ENGLISH_STOP_WORDS)

def overlap(query, source_text):
    qt = toks(query); st = toks(source_text)
    content = [t for t in qt if t not in STOP]
    sset = set(st)
    ratio = (sum(1 for t in content if t in sset) / len(content)) if content else 0.0
    # longest common contiguous token run
    best = 0
    # DP
    prev = [0] * (len(st) + 1)
    for i in range(1, len(qt) + 1):
        cur = [0] * (len(st) + 1)
        for j in range(1, len(st) + 1):
            if qt[i-1] == st[j-1]:
                cur[j] = prev[j-1] + 1
                if cur[j] > best: best = cur[j]
        prev = cur
    return round(ratio, 3), best

PRONOUNS = {'it','its','they','them','their','this','that','these','those','he','she','his','her','we','our'}
FILLER = [
    r'\blet me know\b', r'\bi think\b', r'\byou may want\b', r'\bplease note\b', r'\bfeel free\b',
    r'\bthe page says\b', r'\baccording to the page\b', r'\bhello\b', r'\bhi there\b',
    r'\bhope this helps\b', r'\bkindly\b', r'\bif you have any\b', r'\bfor more details\b',
]
META_Q = [r'\bthis page\b', r'\bthe document\b', r'\bthe text\b', r'\babove\b', r'\bmentioned\b']

rows = [json.loads(l) for l in open('candidates.jsonl')]

# chunk ids for H6
chunk_ids = []
for l in open('/workspace/zerodha_rag/inputs/zerodha_chunks.jsonl'):
    c = json.loads(l)
    if c.get('chunk_id') is not None:
        chunk_ids.append(str(c['chunk_id']))
chunk_id_set = set(chunk_ids)

def h6_hits(obj):
    blob = json.dumps(obj, ensure_ascii=False)
    hits = []
    if re.search(r'chunk_id|chunk_index|token_offset|char_offset|start_offset', blob, re.I):
        hits.append('chunk_field_name')
    for cid in chunk_id_set:
        if len(cid) >= 6 and cid in blob:
            hits.append('chunk_id_value')
            break
    return hits

for r in rows:
    reasons = []
    flags = []
    q = r['query']
    qw = len(q.split())
    if qw < 4 or qw > 25:
        reasons.append(f'R4_word_count_{qw}')
    if any(re.search(p, q, re.I) for p in META_Q):
        reasons.append('R4_meta_reference')
    # dangling it/this as subject without antecedent is hard; flag queries starting with it
    if re.match(r'^(it|this|that|they)\b', q.strip(), re.I):
        reasons.append('R4_dangling_reference')

    if r['answerable']:
        src_text = '\n'.join(pages[u]['raw_markdown'] for u in r['source_urls'] if u in pages)
        ratio, run = overlap(q, src_text)
        r['lexical'] = {'overlap_ratio': ratio, 'longest_shared_run': run}
        if run >= 6:
            reasons.append('R2_longest_shared_run')
        if ratio > 0.85:
            reasons.append('R2_overlap_ratio')
        sts = r['statements']
        if not (1 <= len(sts) <= 5):
            reasons.append('E1_statement_count')
        total = 0
        for st in sts:
            w = st['text'].split(); total += len(w)
            if len(w) > 30:
                reasons.append('E1_statement_over_30_words')
            first = re.sub(r'[^a-z]', '', w[0].lower()) if w else ''
            if first in PRONOUNS:
                reasons.append('E2_pronoun_leading')
            if any(re.search(p, st['text'], re.I) for p in FILLER):
                reasons.append('E4_filler')
            if len(st['quote']) > 300:
                reasons.append('E8_quote_too_long')
            if st['url'] not in pages or norm(st['quote']) not in norm(pages[st['url']]['raw_markdown']):
                reasons.append('E8_quote_not_verbatim')
        if total > 60:
            reasons.append('E1_total_over_60_words')
        if r['query_type'] == 'multi_fact':
            if len(set(st['url'] for st in sts)) < 2:
                reasons.append('E7_multi_fact_single_url')
            if len(sts) < 3:
                reasons.append('E7_multi_fact_fewer_than_3_statements')
    else:
        r['lexical'] = {'overlap_ratio': None, 'longest_shared_run': None}
        if r['statements']:
            reasons.append('unanswerable_has_statements')

    hits = h6_hits({k: r[k] for k in r if k != 'candidate_id'})
    if hits:
        reasons.append('H6_' + '+'.join(hits))
    r['auto_reasons'] = sorted(set(reasons))

# H2 dedupe with bge embeddings
from sentence_transformers import SentenceTransformer
model = SentenceTransformer('BAAI/bge-base-en-v1.5', device='cpu')
emb = model.encode([r['query'] for r in rows], normalize_embeddings=True, batch_size=32)
sim = emb @ emb.T
parent = list(range(len(rows)))
def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]; i = parent[i]
    return i
pairs = []
for i in range(len(rows)):
    for j in range(i+1, len(rows)):
        # noisy variant vs its own base is expected to be similar; still check, but do not drop solely for that if derived
        if sim[i, j] > 0.92:
            a, b = rows[i], rows[j]
            related = a.get('derived_from') == b['candidate_id'] or b.get('derived_from') == a['candidate_id']
            pairs.append((a['candidate_id'], b['candidate_id'], round(float(sim[i, j]), 3), related))
            if not related:
                # mark the later one
                rows[j]['auto_reasons'] = sorted(set(rows[j]['auto_reasons'] + ['H2_duplicate_query']))
                rows[j].setdefault('dup_of', a['candidate_id'])

json.dump(pairs, open('h2_pairs.json', 'w'), indent=1)
with open('candidates_checked.jsonl', 'w', encoding='utf-8') as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')

hist = collections.Counter(x for r in rows for x in r['auto_reasons'])
print('n', len(rows))
print('auto reject reasons', dict(hist))
print('rows with any auto reason', sum(1 for r in rows if r['auto_reasons']))
print('H2 pairs', len(pairs))
for p in pairs:
    print(' pair', p)
for r in rows:
    if r['auto_reasons']:
        print(r['candidate_id'], r['query_type'], r['auto_reasons'], '|', r['query'], '|', r.get('lexical'))
