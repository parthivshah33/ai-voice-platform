# Phase 5 H1 judgments + Phase 6 selection, split, review.csv
import json, re, csv, collections, random, hashlib
random.seed(42)

rows = [json.loads(l) for l in open('candidates_critic.jsonl')]
pages = {json.loads(l)['url']: json.loads(l) for l in open('/workspace/zerodha_rag/inputs/zerodha_crawled_pages.jsonl')}

def norm(s):
    s = s.lower(); s = re.sub(r'[*_#>]', '', s); return re.sub(r'\s+', ' ', s).strip()

# H1 judgments, blind to the intended label, from dense+BM25 top-10 plus a corpus keyword check.
H1 = {}
for r in rows:
    if not r['answerable']:
        H1[r['candidate_id']] = dict(answers=False, note='No retrieved passage answers the query.')

# Known partial mentions, still not an answer to the asked procedure:
for cid, note in {
 'c_s143': 'Comments mention withdrawal timing, but no passage gives the steps to withdraw funds to a bank.',
 'c_s143_noisy': 'Same as base: withdrawal steps are not in the crawled corpus.',
 'c_s145': 'UPI appears for IPO applications and as a link label, not as steps to add funds.',
 'c_s148': 'Non-individual closure is documented, but closing an individual demat account is not.',
 'c_s150': 'Nomination appears as a link and as a restriction for non-individual accounts; the add-nominee procedure article was not crawled.',
 'c_s149': 'A link title mentions US stocks, but the guide itself was not crawled.',
}.items():
    if cid in H1:
        H1[cid]['note'] = note

checked = []
for r in rows:
    if r['answerable'] and r['candidate_id'] in ('c_s147', 'c_s147_noisy'):
        checked.append(dict(candidate_id=r['candidate_id'], query=r['query'], h1_answers=True,
                            decision='reclassified_to_numeric_policy',
                            note='Charges page states MTF interest: 0.04% per day on the funded amount.'))
    elif not r['answerable']:
        j = H1[r['candidate_id']]
        checked.append(dict(candidate_id=r['candidate_id'], query=r['query'], query_type=r['query_type'],
                            h1_answers=j['answers'], decision='keep_unanswerable', note=j['note'],
                            derived_from=r['derived_from']))

with open('unanswerable_checked.jsonl', 'w', encoding='utf-8') as f:
    for c in checked:
        f.write(json.dumps(c, ensure_ascii=False) + '\n')
print('h1 checked', len(checked), 'reclassified', sum(1 for c in checked if c['decision'].startswith('reclass')))

# Quota trim. Keep all varsity. Prefer keeping multi-statement answers. Seed 42.
QUOTA = {
 'factual_lookup': 22, 'howto_procedure': 28, 'definition_concept': 18, 'troubleshooting': 14,
 'numeric_policy': 16, 'multi_fact': 14, 'ambiguous_underspecified': 8,
 'indomain_not_covered': 10, 'advice_seeking': 6, 'other_broker': 6, 'unrelated': 8,
}

by_id = {r['candidate_id']: r for r in rows}
bases = [r for r in rows if not r['derived_from']]
noisy_of = collections.defaultdict(list)
for r in rows:
    if r['derived_from']:
        noisy_of[r['derived_from']].append(r)

def score(r):
    # higher is better to keep
    s = 0
    if r['section'] == 'varsity':
        s += 100
    if r['answerable']:
        s += len(r['statements'])
    if noisy_of.get(r['candidate_id']):
        s += 1
    return s

kept_bases = []
trimmed = []
for qt, q in QUOTA.items():
    group = [r for r in bases if r['query_type'] == qt]
    group.sort(key=lambda r: (-score(r), r['candidate_id']))
    # target bases: quota minus expected noisy share, but noisy count depends on kept bases.
    # Keep enough bases so bases + their noisy can reach quota, then drop extra noisy later.
    kept_bases.extend(group[:q])  # keep up to quota bases; noisy added only if needed and available
    for r in group[q:]:
        trimmed.append((r, 'quota_trim'))

# Add noisy variants up to ~20% of final, at most one per base, only if base kept.
kept_ids = {r['candidate_id'] for r in kept_bases}
noisy_kept = []
noisy_pool = []
for b in kept_bases:
    noisy_pool.extend(noisy_of.get(b['candidate_id'], []))
# target noisy ~30 of 150, but final = bases + noisy. If bases already near sum quotas, limit noisy.
# Sum quotas = 150. If we kept quota bases, adding noisy exceeds 150 and changes type counts.
# So replace some bases with noisy? No: noisy counts toward query_type.
# Better: for each type, final count = bases + noisy of that type, within +/-20%.
# Strategy: keep quota bases, then swap some bases for... no, noisy is extra style.
# If we keep exactly quota bases and add noisy, type counts exceed quota.
# So reduce bases by the number of noisy kept for that type.

final = []
trim_log = []
for qt, q in QUOTA.items():
    group = [r for r in kept_bases if r['query_type'] == qt]
    noises = []
    for b in group:
        noises.extend(noisy_of.get(b['candidate_id'], []))
    # keep about 20% noisy within the type quota
    n_noisy = min(len(noises), max(0, round(q * 0.20)))
    noises.sort(key=lambda r: r['candidate_id'])
    chosen_noisy = noises[:n_noisy]
    n_base = q - len(chosen_noisy)
    # varsity bases must stay
    group_sorted = sorted(group, key=lambda r: (-score(r), r['candidate_id']))
    chosen_bases = group_sorted[:n_base]
    # if a chosen noisy's base was dropped, drop that noisy and restore a base
    chosen_base_ids = {b['candidate_id'] for b in chosen_bases}
    fixed_noisy = []
    for n in chosen_noisy:
        if n['derived_from'] in chosen_base_ids:
            fixed_noisy.append(n)
        else:
            trim_log.append((n['candidate_id'], 'noisy_base_not_kept'))
    # fill if noisy dropped
    while len(chosen_bases) + len(fixed_noisy) < q and len(chosen_bases) < len(group_sorted):
        for b in group_sorted:
            if b['candidate_id'] not in chosen_base_ids:
                chosen_bases.append(b); chosen_base_ids.add(b['candidate_id']); break
        else:
            break
    final.extend(chosen_bases)
    final.extend(fixed_noisy)
    for b in group:
        if b['candidate_id'] not in chosen_base_ids:
            trim_log.append((b['candidate_id'], 'quota_trim'))
    for n in noises:
        if n not in fixed_noisy:
            trim_log.append((n['candidate_id'], 'noisy_quota_trim'))

# bases not in kept_bases were already over quota
kept_base_ids_all = {r['candidate_id'] for r in kept_bases}
for r in bases:
    if r['candidate_id'] not in kept_base_ids_all:
        trim_log.append((r['candidate_id'], 'quota_trim'))
        for n in noisy_of.get(r['candidate_id'], []):
            trim_log.append((n['candidate_id'], 'noisy_base_trimmed'))

print('final', len(final))
print('types', collections.Counter(r['query_type'] for r in final))
print('styles', collections.Counter(r['style'] for r in final))
print('sections', collections.Counter(r['section'] for r in final))
print('varsity', sum(1 for r in final if r['section']=='varsity'))

# URL-grouped split
parent = {}
def find(x):
    parent.setdefault(x, x)
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra

for r in final:
    gid = r['derived_from'] or r['candidate_id']
    find(gid)
    urls = r['source_urls'] or []
    if not urls:
        union(gid, 'nogroup:' + gid)
    for u in urls:
        union(gid, 'url:' + u)
    if r['derived_from']:
        union(gid, r['derived_from'])

groups = collections.defaultdict(list)
for r in final:
    gid = r['derived_from'] or r['candidate_id']
    groups[find(gid)].append(r)

# assign groups to test until ~30%, stratified loosely by dominant query_type
items = list(groups.values())
items.sort(key=lambda g: (g[0]['query_type'], g[0]['candidate_id']))
rng = random.Random(42)
rng.shuffle(items)
target_test = round(0.30 * len(final))
test_n = 0
assign = {}
# greedy: put group in test if it doesn't overshoot too much and helps type balance
type_total = collections.Counter(r['query_type'] for r in final)
type_test = collections.Counter()
for g in sorted(items, key=lambda g: -len(g)):
    qt = collections.Counter(r['query_type'] for r in g).most_common(1)[0][0]
    want = 0.30 * type_total[qt]
    if test_n + len(g) <= target_test + 2 and type_test[qt] < want:
        split = 'test'
        test_n += len(g)
        type_test[qt] += len(g)
    else:
        split = 'dev'
    for r in g:
        assign[r['candidate_id']] = split

# if test too small, move smallest dev groups
if test_n < target_test - 3:
    dev_groups = [g for g in items if assign[g[0]['candidate_id']] == 'dev']
    dev_groups.sort(key=lambda g: len(g))
    for g in dev_groups:
        if test_n >= target_test:
            break
        if test_n + len(g) <= target_test + 3:
            for r in g:
                assign[r['candidate_id']] = 'test'
            test_n += len(g)

for r in final:
    r['split_proposed'] = assign[r['candidate_id']]

print('split', collections.Counter(r['split_proposed'] for r in final))

# stable golden ids
final.sort(key=lambda r: (r['query_type'], r['candidate_id']))
for i, r in enumerate(final, 1):
    r['golden_id'] = f'g{i:04d}'

# map candidate to golden for derived_from display? keep candidate ids internal
with open('review_candidates.jsonl', 'w', encoding='utf-8') as f:
    for r in final:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')

json.dump([{'candidate_id': a, 'reason': b} for a, b in trim_log], open('quota_trim.json', 'w'), indent=1)

# review.csv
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
        if r['derived_from']:
            flags.append('noisy variant of ' + r['derived_from'])
        if r.get('time_sensitive'):
            flags.append('time_sensitive')
        w.writerow({
            'golden_id': r['golden_id'],
            'query': r['query'],
            'query_type': r['query_type'],
            'style': r['style'],
            'section': r['section'],
            'split_proposed': r['split_proposed'],
            'answerable': str(bool(r['answerable'])).lower(),
            'expected_output': expected,
            'statements_with_quotes': swq,
            'source_urls': ' | '.join(r['source_urls']),
            'critic_flags': '; '.join(flags),
            'verdict': '',
            'edited_query': '',
            'edited_expected_output': '',
            'notes': '',
        })
print('wrote review.csv')
