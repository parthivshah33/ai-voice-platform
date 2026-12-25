#!/usr/bin/env python
"""Phase 2: stratified sampling plan (cluster x section) -> sources.jsonl"""
import json, random, collections
from pathlib import Path
SEED = 42
rng = random.Random(SEED)
WORK = Path('/workspace/zerodha_rag/golden/work')
pool = [json.loads(l) for l in open(WORK / 'source_pool.jsonl', encoding='utf-8')]
# drop near-duplicate page (identical to /open-account)
pool = [p for p in pool if not p['url'].endswith('open-account?c=ZMPVAR')]
pages = collections.OrderedDict()
for p in pool:
    pages.setdefault(p['url'], dict(url=p['url'], section=p['section'], cluster_id=p['cluster_id'], title=p['title'], passages=[]))
    pages[p['url']]['passages'].append(p)
pages = list(pages.values())

# topic buckets (manual, URL-based) to avoid topical over-concentration (corpus is dominated by NRI/HUF/corporate account opening)
def topic(u):
    s = u.lower()
    if '/varsity/' in s: return 'varsity'
    if 'nri' in s or 'pis' in s or 'foreign-national' in s: return 'nri'
    if 'huf' in s: return 'huf'
    if any(k in s for k in ['company', 'corporate', 'llp', 'partnership', 'society', 'trust', 'non-individual', 'opc', 'pms-aif']): return 'non_individual'
    if any(k in s for k in ['charges', 'amc', 'brokerage', 'interest-charges', 'calculator', 'bse-transaction']): return 'charges'
    if any(k in s for k in ['kill', 'segment', 'gtt', 'nudge', 'order', 'tpin', 'mis-', 'suspension', 'trade-to-trade', 'mtf', 'irp', '2fa', 'ticket']): return 'trading_support'
    if any(k in s for k in ['privacy', 'terms', 'philosophy', 'disclosures', 'surveillance']): return 'legal_company'
    return 'account_products'
for p in pages:
    p['topic'] = topic(p['url'])

BASE_TARGETS = dict(factual_lookup=26, howto_procedure=33, definition_concept=21, troubleshooting=17,
                    numeric_policy=19, multi_fact=17, ambiguous_underspecified=10)
UNANS = dict(indomain_not_covered=15, advice_seeking=9, other_broker=9, unrelated=12)
SECTION_TARGET = dict(support=0.60, main=0.25, varsity=0.15)  # adjusted from 45/30/25 (see PLAN.md)
TOPIC_CAP = dict(nri=0.16, huf=0.10, non_individual=0.12, varsity=0.15, charges=0.16, trading_support=0.22, legal_company=0.08, account_products=0.25)

n_pages = len(pages)
cl_count = collections.Counter(p['cluster_id'] for p in pages)
big_clusters = sorted(c for c, n in cl_count.items() if n / n_pages >= 0.05)

assign = []  # list of dicts
page_use = collections.Counter()
topic_use = collections.Counter()
section_use = collections.Counter()
cluster_use = collections.Counter()
total_base = sum(BASE_TARGETS.values())

def page_score(p):
    # prefer less-used pages, under-filled sections/topics/clusters
    sec_def = SECTION_TARGET[p['section']] * total_base - section_use[p['section']]
    top_def = TOPIC_CAP[p['topic']] * total_base - topic_use[p['topic']]
    cl_bonus = 2.0 if (p['cluster_id'] in big_clusters and cluster_use[p['cluster_id']] < 2) else 0.0
    return (sec_def / max(1, total_base) * 3 + top_def / max(1, total_base) * 4 - page_use[p['url']] * 1.5 + cl_bonus + rng.random() * 0.3)

# query types ordered: scarce sections first for varsity-friendly types
type_order = ['definition_concept', 'factual_lookup', 'multi_fact', 'numeric_policy', 'howto_procedure', 'troubleshooting', 'ambiguous_underspecified']
for qt in type_order:
    for i in range(BASE_TARGETS[qt]):
        cands = [p for p in pages if page_use[p['url']] < 4]
        if qt == 'troubleshooting':
            pref = [p for p in cands if p['topic'] in ('trading_support', 'nri', 'account_products', 'charges')]
            cands = pref or cands
        if qt == 'numeric_policy':
            pref = [p for p in cands if p['topic'] in ('charges', 'account_products', 'nri', 'huf', 'non_individual', 'trading_support')]
            cands = pref or cands
        p = max(cands, key=page_score)
        bundle = [p]
        if qt == 'multi_fact':
            # partner: same cluster or same topic, different URL, prefer same page's other passage handled later
            partners = [q for q in pages if q['url'] != p['url'] and (q['cluster_id'] == p['cluster_id'] or q['topic'] == p['topic'])]
            if not partners:
                partners = [q for q in pages if q['url'] != p['url']]
            bundle.append(max(partners, key=page_score))
            if rng.random() < 0.35:
                third = [q for q in partners if q['url'] != bundle[1]['url']]
                if third:
                    bundle.append(max(third, key=page_score))
        for b in bundle:
            page_use[b['url']] += 1; topic_use[b['topic']] += 1; section_use[b['section']] += 1; cluster_use[b['cluster_id']] += 1
        assign.append(dict(query_type=qt, pages=bundle))

# styles for base queries: final style targets clean 35, spoken 35, short 10, noisy 20 (noisy are derived later)
styles = ['clean_written'] * 63 + ['spoken_conversational'] * 62 + ['short_keyword'] * 18
rng.shuffle(styles)
personas = ['new_prospect', 'existing_client_issue', 'active_trader', 'long_term_investor_learner', 'non_technical_senior_user']

out = []
sid = 0
for a, st in zip(assign, styles):
    p = a['pages'][0]
    # choose passages: for multi_fact one passage per bundled page; else one passage (prefer content-rich)
    chosen = []
    for b in a['pages']:
        ps = sorted(b['passages'], key=lambda x: -x['words'])
        # rotate among top passages by usage
        pick = ps[page_use[b['url']] % min(3, len(ps))]
        chosen.append(pick['passage_id'])
    if a['query_type'] == 'multi_fact' and len(a['pages']) == 1:
        pass
    out.append(dict(source_id=f's{sid:03d}', query_type=a['query_type'], style=st, persona=personas[sid % len(personas)],
                    section=p['section'], cluster_id=p['cluster_id'], topic=p['topic'],
                    urls=[b['url'] for b in a['pages']], passage_ids=chosen,
                    passage_headings=[next(x['heading'] for x in b['passages'] if x['passage_id'] == c) for b, c in zip(a['pages'], chosen)]))
    sid += 1

# unanswerable slots
for qt, n in UNANS.items():
    for i in range(n):
        out.append(dict(source_id=f's{sid:03d}', query_type=qt, style=None, persona=personas[sid % len(personas)],
                        section='n/a', cluster_id=None, topic=None, urls=[], passage_ids=[], passage_headings=[]))
        sid += 1
ustyles = ['clean_written'] * 20 + ['spoken_conversational'] * 19 + ['short_keyword'] * 6
rng.shuffle(ustyles)
j = 0
for o in out:
    if o['style'] is None:
        o['style'] = ustyles[j]; j += 1

with open(WORK / 'sources.jsonl', 'w', encoding='utf-8') as f:
    for o in out:
        f.write(json.dumps(o, ensure_ascii=False) + '\n')

base = [o for o in out if o['urls']]
print('sources', len(out), 'answerable base', len(base))
print('types', dict(collections.Counter(o['query_type'] for o in out)))
print('styles', dict(collections.Counter(o['style'] for o in out)))
print('sections(answerable)', dict(collections.Counter(o['section'] for o in base)))
print('topics', dict(collections.Counter(o['topic'] for o in base)))
print('clusters', dict(sorted(collections.Counter(o['cluster_id'] for o in base).items())))
print('big clusters (>=5% pages):', big_clusters, {c: cl_count[c] for c in big_clusters}, 'n_pages', n_pages)
print('distinct urls used', len(page_use))
