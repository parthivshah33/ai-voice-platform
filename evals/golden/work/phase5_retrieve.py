# Phase 5 H1: top-10 exact BGE and BM25 for every unanswerable candidate.
import json, re
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

chunks = [json.loads(l) for l in open('/workspace/zerodha_rag/inputs/zerodha_chunks.jsonl')]
emb = np.load('/workspace/zerodha_rag/inputs/embeddings__zerodha__baai_bge_base_en_v1_5.npy')
ids = json.load(open('/workspace/zerodha_rag/inputs/embeddings__zerodha__baai_bge_base_en_v1_5.ids.json'))
by_id = {c['chunk_id']: c for c in chunks}
ordered = [by_id[i] for i in ids]
assert len(ordered) == emb.shape[0]

def node(c):
    return f"{c.get('context') or ''}\n{c.get('text') or ''}"

def tok(s):
    return re.findall(r"[a-z0-9]+", s.lower())

bm25 = BM25Okapi([tok(node(c)) for c in ordered])
model = SentenceTransformer('BAAI/bge-base-en-v1.5', device='cpu')
PREFIX = "Represent this sentence for searching relevant passages: "

rows = [json.loads(l) for l in open('candidates_critic.jsonl')]
uns = [r for r in rows if not r['answerable']]
qemb = model.encode([PREFIX + r['query'] for r in uns], normalize_embeddings=True, batch_size=16)

out = []
view = []
for r, qv in zip(uns, qemb):
    scores = emb @ qv
    dense_idx = np.argsort(-scores)[:10]
    bm_scores = bm25.get_scores(tok(r['query']))
    bm_idx = np.argsort(-bm_scores)[:10]
    dense = [dict(rank=k+1, score=round(float(scores[i]), 4), url=ordered[i]['url'], text=node(ordered[i])[:700]) for k, i in enumerate(dense_idx)]
    bm = [dict(rank=k+1, score=round(float(bm_scores[i]), 3), url=ordered[i]['url'], text=node(ordered[i])[:700]) for k, i in enumerate(bm_idx)]
    out.append(dict(candidate_id=r['candidate_id'], query=r['query'], query_type=r['query_type'], dense_top10=dense, bm25_top10=bm))
    view.append(f"\n===== {r['candidate_id']} | {r['query']}")
    seen = set()
    view.append('-- dense --')
    for d in dense:
        key = d['text'][:120]
        view.append(f"D{d['rank']} {d['score']} {d['url'][-55:]}\n{d['text'][:420].replace(chr(10),' ')}")
        seen.add(key)
    view.append('-- bm25 --')
    for d in bm:
        key = d['text'][:120]
        if key in seen:
            view.append(f"B{d['rank']} {d['score']} DUP {d['url'][-55:]}")
            continue
        view.append(f"B{d['rank']} {d['score']} {d['url'][-55:]}\n{d['text'][:420].replace(chr(10),' ')}")

json.dump(out, open('h1_retrieval.json', 'w'), ensure_ascii=False, indent=1)
open('h1_view.txt', 'w').write('\n'.join(view))
print('unanswerable', len(uns), 'view chars', sum(len(x) for x in view))
