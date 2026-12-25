#!/usr/bin/env python
"""Phase 0/1: recon + source pool from full pages (never chunks for text)."""
import json, re, hashlib, collections, statistics
from urllib.parse import urlparse
from pathlib import Path
import numpy as np

SEED = 42
ROOT = Path('/workspace/zerodha_rag')
INP = ROOT / 'inputs'
WORK = ROOT / 'golden' / 'work'
WORK.mkdir(parents=True, exist_ok=True)

pages = [json.loads(l) for l in open(INP / 'zerodha_crawled_pages.jsonl', encoding='utf-8')]
chunks = [json.loads(l) for l in open(INP / 'zerodha_chunks.jsonl', encoding='utf-8')]
emb = np.load(INP / 'embeddings__zerodha__baai_bge_base_en_v1_5.npy')
ids = json.load(open(INP / 'embeddings__zerodha__baai_bge_base_en_v1_5.ids.json'))
assert len(ids) == emb.shape[0] == len(chunks)
id2row = {c: i for i, c in enumerate(ids)}
# align embeddings to chunk file order via chunk_id (used only for clustering)
emb_by_chunk = {cid: emb[id2row[cid]] for cid in ids}

def section_of(u):
    p = urlparse(u)
    if p.netloc.startswith('support.'):
        return 'support'
    if p.path.startswith('/varsity') and p.netloc in ('zerodha.com', 'www.zerodha.com'):
        return 'varsity'
    return 'main'

def norm(s):
    s = s.lower(); s = re.sub(r'[*_#>]', '', s); return re.sub(r'\s+', ' ', s).strip()

def link_ratio(md):
    lines = [l for l in md.split('\n') if l.strip()]
    if not lines:
        return 1.0
    ll = sum(1 for l in lines if re.match(r'^\s*(\d+\.|\*|-)?\s*\[.*\]\(.*\)\s*$', l))
    return ll / len(lines)

def clean_page(p):
    """Return (body_markdown, notes). Body is a verbatim slice of raw_markdown (comments/nav/related removed)."""
    raw = p['raw_markdown'] or ''
    u = p['url']; notes = []
    sec = section_of(u)
    body = raw
    if sec == 'support':
        m = re.search(r'^# ', raw, re.M)
        if m:
            body = raw[m.start():]
        k = body.find('\nRelated articles')
        if k != -1:
            body = body[:k]
        k = body.find('\n×\nOpen tickets')
        if k != -1:
            body = body[:k]
    else:
        m = re.search(r'\n\[\d[\d,]*\]\([^)]*#comments\)', body)
        if m:
            body = body[:m.start()]; notes.append('comments_removed')
        k = body.find('### Leave a Reply')
        if k != -1:
            body = body[:k]; notes.append('comments_removed')
    return body.strip('\n'), notes

def plain_words(md):
    t = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', md)
    t = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', t)
    return t.split()

# ---------- classification ----------
recs = []
for i, p in enumerate(pages):
    u = p['url']; raw = p['raw_markdown'] or ''
    body, notes = clean_page(p)
    rec = dict(idx=i, url=u, title=p['title'], section=section_of(u), depth=p['depth'], crawled_at=p['crawled_at'],
               raw_words=len(raw.split()), body_words=len(plain_words(body)), fit_words=len((p['fit_markdown'] or '').split()),
               link_ratio=round(link_ratio(body), 3), body=body, notes=notes, drop_reason=None)
    recs.append(rec)

by_hash = collections.defaultdict(list)
for r in recs:
    by_hash[hashlib.md5(norm(r['body']).encode()).hexdigest()].append(r)

chunks_by_url = collections.defaultdict(list)
for c in chunks:
    chunks_by_url[c['url']].append(c)

def classify(r):
    u = r['url']; t = (r['title'] or '')
    path = urlparse(u).path
    if 'Kite Connect Login' in t:
        return 'login_page'
    if r['raw_words'] < 150:
        return 'too_short_raw<150'
    if 'kite-demo.zerodha.com' in u:
        return 'demo_app_ui'
    if 'support.zerodha.com/contact-us' in u:
        return 'contact_form'
    if r['section'] == 'support' and '/articles/' not in u:
        return 'support_listing'
    if r['section'] == 'varsity':
        if re.search(r'/varsity/?$', path) or '/varsity/module' in path or path.rstrip('/').endswith(('/modules', '/video-modules', '/junior', '/certified')):
            # module pages are chapter listings; Hindi module pages too
            return 'varsity_listing'
    if r['body_words'] < 50:
        return 'too_short_body<50'
    if r['body_words'] < 150 and '/articles/' not in u and '/chapter/' not in u and '?comments=all' not in u:
        return 'too_short_body<150'
    if r['link_ratio'] > 0.6:
        return 'listing_link_heavy'
    return None

for r in recs:
    r['drop_reason'] = classify(r)

# duplicates: keep one canonical per identical cleaned body. Prefer URL that has chunks, then https, then shortest URL.
dup_groups = []
for h, grp in by_hash.items():
    if len(grp) < 2:
        continue
    grp_sorted = sorted(grp, key=lambda r: ('?' in r['url'], '/chapter/' not in r['url'] and '/articles/' not in r['url'], r['url'] not in chunks_by_url, not r['url'].startswith('https://'), len(r['url']), r['url']))
    canon = grp_sorted[0]
    dup_groups.append([g['url'] for g in grp_sorted])
    for g in grp_sorted[1:]:
        if g['drop_reason'] is None:
            g['drop_reason'] = 'duplicate_of:' + canon['url']
    canon['aliases'] = [g['url'] for g in grp_sorted[1:]]

kept = [r for r in recs if r['drop_reason'] is None]

# near-duplicates among kept: 5-shingle Jaccard on plain body words >= 0.8
def shingles(ws, n=5):
    ws = [w.lower() for w in ws]
    return set(tuple(ws[i:i+n]) for i in range(max(0, len(ws)-n+1)))
sh = {r['url']: shingles(plain_words(r['body'])) for r in kept}
near = []
for a in range(len(kept)):
    for b in range(a+1, len(kept)):
        A, B = sh[kept[a]['url']], sh[kept[b]['url']]
        if not A or not B: continue
        j = len(A & B) / len(A | B)
        if j >= 0.8:
            near.append((round(j, 3), kept[a]['url'], kept[b]['url']))

# ---------- passages ----------
def tok_est(s):
    # rough token estimate: words * 1.35
    return int(len(s.split()) * 1.35)

def split_long(text, limit_tokens=1500):
    if tok_est(text) <= limit_tokens:
        return [text]
    paras = re.split(r'\n\s*\n', text)
    out, cur = [], ''
    for para in paras:
        if cur and tok_est(cur + '\n\n' + para) > limit_tokens:
            out.append(cur); cur = para
        else:
            cur = (cur + '\n\n' + para) if cur else para
    if cur: out.append(cur)
    # if a single paragraph is still too long, split by lines
    final = []
    for o in out:
        if tok_est(o) <= limit_tokens * 1.2:
            final.append(o); continue
        cur = ''
        for ln in o.split('\n'):
            if cur and tok_est(cur + '\n' + ln) > limit_tokens:
                final.append(cur); cur = ln
            else:
                cur = (cur + '\n' + ln) if cur else ln
        if cur: final.append(cur)
    return final

pool = []
pid = 0
for r in kept:
    body = r['body']
    # heading-delimited: split at headings of level 1-3
    parts = re.split(r'(?m)^(?=#{1,3}\s)', body)
    parts = [p for p in parts if p.strip()]
    # merge tiny heading sections (<40 words) into the following/previous one
    merged = []
    for p in parts:
        if merged and len(plain_words(merged[-1])) < 40:
            merged[-1] = merged[-1] + '\n' + p
        else:
            merged.append(p)
    if len(merged) > 1 and len(plain_words(merged[-1])) < 40:
        merged[-2] += '\n' + merged[-1]; merged.pop()
    p_i = 0
    for m in merged:
        for piece in split_long(m):
            hm = re.match(r'^(#{1,3})\s*(.+)', piece.strip())
            heading = re.sub(r'[*_]', '', hm.group(2)).strip() if hm else ''
            if len(plain_words(piece)) < 25:
                continue
            pool.append(dict(passage_id=f'p{pid:04d}', url=r['url'], title=r['title'], section=r['section'],
                             heading=heading, text=piece.strip(), words=len(plain_words(piece)),
                             crawled_at=r['crawled_at'], aliases=r.get('aliases', [])))
            pid += 1; p_i += 1

# ---------- clustering: mean-pool cached chunk embeddings per URL ----------
url_vec = {}
for u, cs in chunks_by_url.items():
    vs = [emb_by_chunk[c['chunk_id']] for c in cs if c['chunk_id'] in emb_by_chunk]
    if vs:
        v = np.mean(vs, axis=0); url_vec[u] = v / (np.linalg.norm(v) + 1e-12)

from sklearn.cluster import KMeans
kept_urls = [r['url'] for r in kept]
missing = [u for u in kept_urls if u not in url_vec]
# pages kept but without chunks: use cached embedding of an alias if available, else encode body with bge (doc side, no prefix)
alias_used = {}
model = None
extra = {}
for r in kept:
    u = r['url']
    if u in url_vec: continue
    for a in r.get('aliases', []):
        if a in url_vec:
            url_vec[u] = url_vec[a]; alias_used[u] = a; break
need_encode = [r for r in kept if r['url'] not in url_vec]
if need_encode:
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer('BAAI/bge-base-en-v1.5', device='cpu')
    vs = model.encode([r['body'][:6000] for r in need_encode], normalize_embeddings=True)
    for r, v in zip(need_encode, vs):
        url_vec[r['url']] = v

# cluster over ALL crawled pages that have chunk embeddings (corpus structure), then map kept pages
all_urls = sorted(url_vec)
X = np.stack([url_vec[u] for u in all_urls])
km = KMeans(n_clusters=20, random_state=SEED, n_init=10).fit(X)
cl = {u: int(c) for u, c in zip(all_urls, km.labels_)}
for p in pool:
    p['cluster_id'] = cl[p['url']]

with open(WORK / 'source_pool.jsonl', 'w', encoding='utf-8') as f:
    for p in pool:
        f.write(json.dumps(p, ensure_ascii=False) + '\n')

# ---------- recon report ----------
recon = dict(
    n_pages=len(pages),
    pages_by_section=dict(collections.Counter(r['section'] for r in recs)),
    chunks=len(chunks),
    chunks_by_section=dict(collections.Counter(section_of(c['url']) for c in chunks)),
    chunk_urls=len(chunks_by_url),
    raw_words_quantiles={q: int(np.percentile([r['raw_words'] for r in recs], q)) for q in (0, 10, 25, 50, 75, 90, 100)},
    fit_words_quantiles={q: int(np.percentile([r['fit_words'] for r in recs], q)) for q in (0, 10, 25, 50, 75, 90, 100)},
    fit_empty=sum(1 for r in recs if r['fit_words'] == 0),
    drop_reasons=dict(collections.Counter((r['drop_reason'] or 'KEPT').split(':')[0] for r in recs)),
    kept_pages=len(kept),
    kept_by_section=dict(collections.Counter(r['section'] for r in kept)),
    exact_dup_groups=dup_groups,
    near_dup_pairs=near,
    passages=len(pool),
    passages_by_section=dict(collections.Counter(p['section'] for p in pool)),
    kept_urls_without_chunks=missing,
    cluster_from_alias=alias_used,
    cluster_encoded_body=[r['url'] for r in need_encode],
    crawled_at_range=[min(r['crawled_at'] for r in recs), max(r['crawled_at'] for r in recs)],
)
pages_per_cluster = collections.Counter(cl[u] for u in kept_urls)
recon['kept_pages_per_cluster'] = dict(sorted(pages_per_cluster.items()))
cl_sections = collections.defaultdict(collections.Counter)
for u in kept_urls:
    cl_sections[cl[u]][section_of(u)] += 1
recon['cluster_sections'] = {k: dict(v) for k, v in sorted(cl_sections.items())}
cl_titles = collections.defaultdict(list)
for r in kept:
    cl_titles[cl[r['url']]].append((r['title'] or '')[:50])
recon['cluster_titles'] = {k: v[:6] for k, v in sorted(cl_titles.items())}
json.dump(recon, open(WORK / 'recon.json', 'w'), indent=1, ensure_ascii=False)
with open(WORK / 'page_classification.jsonl', 'w', encoding='utf-8') as f:
    for r in recs:
        d = {k: v for k, v in r.items() if k != 'body'}
        d['cluster_id'] = cl.get(r['url'])
        f.write(json.dumps(d, ensure_ascii=False) + '\n')
print(json.dumps({k: v for k, v in recon.items() if k not in ('cluster_titles',)}, indent=1, ensure_ascii=False))
for k, v in recon['cluster_titles'].items():
    print(k, v)
