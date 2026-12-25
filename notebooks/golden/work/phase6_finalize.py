# Recompute URL-grouped split after varsity swap, validate final review set, rewrite review.csv
import json, re, csv, collections, random
import numpy as np

final = json.load(open('review_candidates_swap.json'))
pages = {json.loads(l)['url']: json.loads(l) for l in open('/workspace/zerodha_rag/inputs/zerodha_crawled_pages.jsonl')}
pool = {json.loads(l)['passage_id']: json.loads(l) for l in open('source_pool.jsonl')}
srcs = {json.loads(l)['source_id']: json.loads(l) for l in open('sources.jsonl')}

def norm(s):
    s = s.lower(); s = re.sub(r'[*_#>]', '', s); return re.sub(r'\s+', ' ', s).strip()
def toks(s):
    return re.findall(r"[a-z0-9]+", s.lower())

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
STOP = set(ENGLISH_STOP_WORDS)

def runlen(query, text):
    qt = toks(query); st = toks(text); best = 0
    prev = [0]*(len(st)+1)
    for i in range(1, len(qt)+1):
        cur = [0]*(len(st)+1)
        for j in range(1, len(st)+1):
            if qt[i-1] == st[j-1]:
                cur[j] = prev[j-1] + 1
                best = max(best, cur[j])
        prev = cur
    return best

PRONOUNS = {'it','its','they','them','their','this','that','these','those','he','she','his','her'}
issues = []
for r in final:
    if r['answerable']:
        base = r['derived_from'][2:] if r.get('derived_from') else r['source_id']
        if base in srcs and srcs[base].get('passage_ids'):
            text = '\n'.join(pool[p]['text'] for p in srcs[base]['passage_ids'] if p in pool)
        else:
            text = '\n'.join(pages[u]['raw_markdown'] for u in r['source_urls'] if u in pages)
        st = set(toks(text))
        content = [t for t in toks(r['query']) if t not in STOP]
        miss = [t for t in content if t not in st]
        ratio = (len(content)-len(miss))/len(content) if content else 0.0
        run = runlen(r['query'], text)
        r['lexical'] = {'overlap_ratio': round(ratio, 3), 'longest_shared_run': run, 'basis': 'assigned_passage_or_source_page'}
        if ratio > 0.85 or run >= 6:
            issues.append((r['candidate_id'], 'R2', round(ratio,3), run, r['query']))
        qw = len(r['query'].split())
        if not 4 <= qw <= 25:
            issues.append((r['candidate_id'], 'R4', qw, r['query']))
        total = 0
        for s in r['statements']:
            total += len(s['text'].split())
            if len(s['text'].split()) > 30:
                issues.append((r['candidate_id'], 'E1_stmt'))
            first = re.sub(r'[^a-z]', '', s['text'].split()[0].lower())
            if first in PRONOUNS:
                issues.append((r['candidate_id'], 'E2', s['text'][:40]))
            if s['url'] not in pages or norm(s['quote']) not in norm(pages[s['url']]['raw_markdown']) or len(s['quote']) > 300:
                issues.append((r['candidate_id'], 'E8', s['quote'][:60]))
        if total > 60:
            issues.append((r['candidate_id'], 'E1_total', total))
        if r['query_type'] == 'multi_fact' and len(set(s['url'] for s in r['statements'])) < 2:
            issues.append((r['candidate_id'], 'E7'))
    else:
        r['lexical'] = {'overlap_ratio': None, 'longest_shared_run': None}

print('issues', len(issues))
for x in issues:
    print(x)

# split
parent = {}
def find(x):
    parent.setdefault(x, x)
    while parent[x] != x:
        parent[x] = parent[parent[x]]; x = parent[x]
    return x
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra

for r in final:
    gid = r['derived_from'] or r['candidate_id']
    find(gid)
    urls = r.get('source_urls') or []
    if not urls:
        union(gid, 'nogroup:' + gid)
    for u in urls:
        union(gid, 'url:' + u)

groups = collections.defaultdict(list)
for r in final:
    gid = r['derived_from'] or r['candidate_id']
    groups[find(gid)].append(r)
items = list(groups.values())
rng = random.Random(42)
items.sort(key=lambda g: (g[0]['query_type'], g[0]['candidate_id']))
rng.shuffle(items)
target_test = round(0.30 * len(final))
type_total = collections.Counter(r['query_type'] for r in final)
type_test = collections.Counter()
test_n = 0
assign = {}
for g in sorted(items, key=lambda g: -len(g)):
    qt = collections.Counter(r['query_type'] for r in g).most_common(1)[0][0]
    want = 0.30 * type_total[qt]
    if test_n + len(g) <= target_test + 2 and type_test[qt] + len(g) <= want + 2:
        split = 'test'; test_n += len(g); type_test[qt] += len(g)
    else:
        split = 'dev'
    for r in g:
        assign[r['candidate_id']] = split
if test_n < target_test - 2:
    for g in sorted(items, key=lambda g: len(g)):
        if assign[g[0]['candidate_id']] != 'dev':
            continue
        if test_n >= target_test:
            break
        if test_n + len(g) <= target_test + 2:
            for r in g:
                assign[r['candidate_id']] = 'test'
            test_n += len(g)
for r in final:
    r['split_proposed'] = assign[r['candidate_id']]

# noisy stays with base
by = {r['candidate_id']: r for r in final}
for r in final:
    if r.get('derived_from') and r['derived_from'] in by:
        if r['split_proposed'] != by[r['derived_from']]['split_proposed']:
            print('SPLIT MISMATCH', r['candidate_id'])

final.sort(key=lambda r: (r['query_type'], r['candidate_id']))
for i, r in enumerate(final, 1):
    r['golden_id'] = f'g{i:04d}'

with open('review_candidates.jsonl', 'w', encoding='utf-8') as f:
    for r in final:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
with open('filtered.jsonl', 'w', encoding='utf-8') as f:
    for r in final:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')

cols = ['golden_id','query','query_type','style','section','split_proposed','answerable','expected_output','statements_with_quotes','source_urls','critic_flags','verdict','edited_query','edited_expected_output','notes']
with open('../review.csv', 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for r in final:
        if r['answerable']:
            expected = ' '.join(s['text'] for s in r['statements'])
            swq = ' || '.join(f"{s['text']} [quote: {s['quote']}] ({s['url']})" for s in r['statements'])
        else:
            expected = ''
            swq = ''
        flags = list(r.get('critic_flags') or [])
        if r.get('derived_from'):
            flags.append('noisy variant of ' + r['derived_from'])
        if r.get('time_sensitive'):
            flags.append('time_sensitive')
        w.writerow({
            'golden_id': r['golden_id'], 'query': r['query'], 'query_type': r['query_type'],
            'style': r['style'], 'section': r['section'], 'split_proposed': r['split_proposed'],
            'answerable': str(bool(r['answerable'])).lower(), 'expected_output': expected,
            'statements_with_quotes': swq, 'source_urls': ' | '.join(r.get('source_urls') or []),
            'critic_flags': '; '.join(flags), 'verdict': '', 'edited_query': '',
            'edited_expected_output': '', 'notes': '',
        })

print('n', len(final))
print('types', dict(collections.Counter(r['query_type'] for r in final)))
print('styles', dict(collections.Counter(r['style'] for r in final)))
print('sections', dict(collections.Counter(r['section'] for r in final)))
print('split', dict(collections.Counter(r['split_proposed'] for r in final)))
print('split x type')
ct = collections.Counter((r['split_proposed'], r['query_type']) for r in final)
for k in sorted(ct):
    print(k, ct[k])
ans = [r for r in final if r['answerable']]
sc = collections.Counter(len(r['statements']) for r in ans)
print('stmt', dict(sorted(sc.items())), 'mean', round(sum(len(r['statements']) for r in ans)/len(ans), 2),
      'share>=2', round(sum(1 for r in ans if len(r['statements'])>=2)/len(ans), 3), 'answerable', len(ans))
ratios = [r['lexical']['overlap_ratio'] for r in ans]
runs = [r['lexical']['longest_shared_run'] for r in ans]
import statistics
print('overlap median', statistics.median(ratios), 'mean', round(statistics.mean(ratios),3), 'min', min(ratios), 'max', max(ratios))
print('run dist', dict(sorted(collections.Counter(runs).items())))
print('time_sensitive', sum(1 for r in final if r.get('time_sensitive')))
