# Rewrite queries that fail passage-level R2, using everyday wording not copied from the source.
# Noisy variants are regenerated from the rewritten base where the base changed.
import json

REW = {
's003': 'my market order got rejected saying there are no trades, what now',
's004': 'which depository details do I give my old broker to shift my shares here',
's021': 'why are my buys blocked with a message that credit is not allowed',
's024': 'after shifting from Orbis to a non PIS setup, which products can I use',
's025': 'can one NRI portfolio scheme account be linked with two brokers',
's033': 'what exactly is a smallcase basket',
's034': 'which paperwork is required to switch from NRO PIS to NRO non PIS',
's042': 'can I bid for an IPO on kite and pay through UPI',
's043': 'why must I send the HDFC E-Net form, and how many days does approval take',
's046': 'which paperwork should I keep ready to open an account online',
's049': 'if KYC is already registered, what balance sheet and annexure must a trust and a company each send',
's050': 'why is my kite balance smaller than my PIS balance, how do I add money to non-PIS, and can NRIs do intraday',
's051': 'why would Zerodha ask me to redo KYC, and what happens if I skip it? Also, can NRIs trade intraday?',
's052': 'BSE transaction charges January 2027 revision, delivery brokerage',
's053': 'what does impact cost tell me about a stock, how do I hedge shares I already hold using futures, and what is earmarking?',
's055': 'brokerage on options, and HUF equity delivery brokerage',
's058': 'how often can I trade a GSM stage three stock, and how does the kite app code behave on web login?',
's063': 'so when I short a stock, do I have to buy it back the same day, and what really is a social stock exchange?',
's065': 'which paperwork is required to replace a partner in a partnership account',
's066': 'can a nominee be added for an HUF demat account',
's068': 'what does ancestral PAN mean for an HUF',
's069': 'who is allowed to open an NRI demat account',
's075': 'can a company or partnership sign up for a Zerodha account online',
's076': 'tax advantages of an HUF demat account',
's078': 'what are the signup and yearly maintenance fees for a corporate account',
's079': 'if I start an HUF account after the previous karta died, what extra document do I need?',
's080': 'can a partnership firm keep both trading and demat accounts in the firm own name',
's081': 'what is an overseas corporate body, and can it invest in Indian equities?',
's087': 'where can I see why my order was rejected if it is missing from the order book?',
's099': 'how do I shift my holdings to Zerodha if my current broker is on NSDL?',
's100': 'where can I check if a stock I own has been halted?',
's103': 'how can I modify the price of an order that is still waiting?',
's104': 'how can I bid for an IPO online?',
's108': 'which securities do the revised BSE equity cash transaction charges cover?',
's111': 'how do I sell a stock short?',
's112': 'what does IRP mean for a company facing insolvency',
's114': 'which organisations are allowed to list on the social stock exchange?',
's115': 'how do I wake up my dormant Zerodha account, and how long does it take?',
's116': 'market order got rejected, should I try a limit order',
's124': 'why does kite warn that my large order will be split into smaller orders?',
's134': 'when will I receive my contract note',
's135': 'can I get a copy of my personal data',
's141': 'how is a HUF taxed on its investments',
's142': 'getting documents notarised as an NRI',
}

rows = [json.loads(l) for l in open('candidates.jsonl')]
log = []
by = {r['candidate_id']: r for r in rows}
for sid, nq in REW.items():
    r = by['c_' + sid]
    log.append(dict(candidate_id=r['candidate_id'], old=r['query'], new=nq, reason='R2 rewrite'))
    r['query'] = nq

# update noisy variants of rewritten bases, keeping a perturbation
NOISY_FIX = {
's004': 'which depository details do I give my old broker to shift my shares here',
's033': 'what exactly is a small case basket',
's042': 'can I bid for an IPO on kait and pay through UPI',
's055': 'brokerage on options and HUF equity delivery brokarage',
's068': 'what does ancestral pan mean for HUF',
's078': 'what are the signup and yearly maintainance fees for a corporate account',
's099': 'how do I shift my holdings to zero dha if my current broker is on NSDL',
's103': 'how can I modify the price of an order that is still waitng',
's111': 'how do I sell a stok short',
's115': 'how do I wake up my dormant zero dha account and how long does it take',
}
for sid, nq in NOISY_FIX.items():
    cid = 'c_' + sid + '_noisy'
    if cid not in by:
        continue
    log.append(dict(candidate_id=cid, old=by[cid]['query'], new=nq, reason='noisy regenerated after base rewrite'))
    by[cid]['query'] = nq

with open('candidates.jsonl', 'w', encoding='utf-8') as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
json.dump(log, open('r2_rewrites.json', 'w'), ensure_ascii=False, indent=1)
print('rewrites', len(log))
