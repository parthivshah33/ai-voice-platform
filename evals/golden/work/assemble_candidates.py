# Assemble Phase 3 candidates: answerable bases + unanswerable + noisy variants (R5).
import json, collections, random
random.seed(42)

srcs = {json.loads(l)['source_id']: json.loads(l) for l in open('sources.jsonl')}
ans = json.load(open('candidates_answerable_clean.json'))
un = json.load(open('gen_unans.json'))

def typ(a):
    return a.get('query_type_final') or a.get('query_type_override') or srcs[a['source_id']]['query_type']

rows = []
for a in sorted(ans, key=lambda a: a['source_id']):
    s = srcs[a['source_id']]
    rows.append(dict(
        candidate_id='c_' + a['source_id'],
        source_id=a['source_id'],
        query=a['query'],
        statements=a['statements'],
        answerable=True,
        query_type=typ(a),
        style=a.get('style_override') or s['style'],
        persona=s['persona'],
        section=s['section'],
        cluster_id=s['cluster_id'],
        topic=s.get('topic'),
        time_sensitive=bool(a.get('time_sensitive')),
        derived_from=None,
        source_urls=sorted(set(s['urls']) | set(st['url'] for st in a['statements'])),
        gen_note=a.get('gen_note'),
    ))

un_slots = [s for s in srcs.values() if not s['urls']]
un_slots.sort(key=lambda s: s['source_id'])
assert len(un_slots) == len(un) == 45
for s, u in zip(un_slots, un):
    assert s['query_type'] == u['query_type'], (s['source_id'], s['query_type'], u['query_type'])
    rows.append(dict(
        candidate_id='c_' + s['source_id'],
        source_id=s['source_id'],
        query=u['query'],
        statements=[],
        answerable=False,
        query_type=s['query_type'],
        style=s['style'],
        persona=s['persona'],
        section='none',
        cluster_id=None,
        topic=None,
        time_sensitive=False,
        derived_from=None,
        source_urls=[],
        gen_note='unanswerable candidate; verified in Phase 5',
    ))

# Noisy variants: controlled ASR/typo perturbations of clean bases. Same expected answer.
NOISY = {
 's001': 'what does a d mat account mean',
 's004': 'what are zero dha DP details for moving shares from another broker',
 's013': 'zerodha intraday brokerage per trade',  # placeholder replaced below
 's014': 'where can I see which trading segments are active on my account',
 's023': 'how do I switch off futures and options on my account',
 's026': 'I forgot my CDSL T pin how can I get it again from the kait app',
 's033': 'what is a small case',
 's040': 'how much does the kait connect API cost per month',
 's042': 'can I apply for IPO through kait using UPI',
 's055': 'options brokerage HUF equity delivery brokerage',
 's064': 'is the interest I earn in NRO account taxed and what about NRE account',
 's068': 'what is an ancestral pan for HUF',
 's084': 'can I trade commodity futures like gold or oil with zero dha',
 's091': 'is opening a zerodha account free and is equity delivery free',
 's095': 'what STT applies to futures and to options',
 's101': 'how do I authorise holdings for a sell G T T and how long does the authorisation last',
 's103': 'how can I change the price of an order that is still pending',
 's107': 'what do I need for the first login to the kait mobile app',
 's111': 'how do I short a stock',
 's115': 'how do I reactivate my dormant zero dha account and how long does it take',
 's120': 'why wont kait let me place an intraday order on this stock',
 's122': 'why cant I buy this stock it says purchases are blocked',
 's128': 'my PIS account is already mapped to another broker can I still link it to zero dha',
 's131': 'I am a foreign national living in a grey listed country can I open a zerodha account',
 's143': 'how do I withdraw money from my zero dha trading account to my bank',
 's147': 'what is the intrest rate on margin trading facility',
 's158': 'which stock should I buy tooday',
 's167': 'what is groww brokerage for delivery trades',
 's176': 'whats the whether like today',
 's005': 'how much does it cost to switch the PIS bank linked to my NRI account and how long does it take',
 's035': 'what is the yearly d mat maintenance charge for an individual account and for an NRI account',
 's070': 'whats the maintenance charge for an LLP account and is it charged every quarter',
 's078': 'what are the account opening and maintenance charges for a corporate account',
 's093': 'how do I regenerate my CDSL T pin from the CDSL website',
 's099': 'how do I move my holdings to zero dha if my current broker is on NSDL',
 's117': 'I deactivated F and O on my account how do I get it back',
 's119': 'I paused trading with kill switch how do I turn my segment back on',
 's045': 'Im moving abroad can I change my resident account to an NRI one and how long does that take',
}
# Replace placeholders that were identical to the base with real perturbations.
NOISY['s013'] = 'zero dha intraday brokerage per trade'
NOISY['s014'] = 'where can I see which trading segments are active on my acount'
NOISY['s023'] = 'how do I switch off futures and options on my acount'
NOISY['s055'] = 'options brokarage, HUF equity delivery brokerage'
NOISY['s091'] = 'is opening a zero dha account free and is equity delivery free'
NOISY['s095'] = 'what S T T applies to futures and to options'
NOISY['s103'] = 'how can I change the price of an order that is still pendng'
NOISY['s111'] = 'how do I short a stok'
NOISY['s167'] = 'what is grow brokerage for delivery trades'
NOISY['s005'] = 'how much does it cost to switch the PIS bank linked to my NRI account and how long does it takee'
NOISY['s078'] = 'what are the account opening and maintainance charges for a corporate account'

by_sid = {r['source_id']: r for r in rows}
noisy_rows = []
for sid, nq in NOISY.items():
    base = by_sid[sid]
    if nq.strip().lower() == base['query'].strip().lower():
        raise SystemExit(f'noisy identical to base: {sid}')
    nr = dict(base)
    nr['candidate_id'] = 'c_' + sid + '_noisy'
    nr['query'] = nq
    nr['style'] = 'noisy'
    nr['derived_from'] = base['candidate_id']
    nr['statements'] = [dict(st) for st in base['statements']]
    nr['source_urls'] = list(base['source_urls'])
    nr['gen_note'] = 'noisy variant (R5) of ' + base['candidate_id']
    noisy_rows.append(nr)

rows.extend(noisy_rows)
with open('candidates.jsonl', 'w', encoding='utf-8') as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')

print('total', len(rows), 'noisy', len(noisy_rows))
print('types', collections.Counter(r['query_type'] for r in rows))
print('styles', collections.Counter(r['style'] for r in rows))
print('answerable', collections.Counter(r['answerable'] for r in rows))
