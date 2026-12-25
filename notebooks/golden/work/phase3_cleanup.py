# Phase 3 cleanup: length fixes (E1 total <= 60 words, R4 4-25 words) and intent-based query_type labels.
import json, collections
ans = json.load(open('candidates_answerable_repaired.json'))
by = {a['source_id']: a for a in ans}
log = []

def q(sid, new):
    log.append(dict(source_id=sid, field='query', old=by[sid]['query'], new=new))
    by[sid]['query'] = new

def st(sid, idx, new):
    log.append(dict(source_id=sid, field=f'statement[{idx}]', old=by[sid]['statements'][idx]['text'], new=new))
    by[sid]['statements'][idx]['text'] = new

q('s001', 'what does a demat account mean')
q('s105', 'what does impact cost mean')
q('s112', 'what does IRP mean for a company')
q('s134', 'when will I get my contract note')
q('s136', 'where can I see past platform issues')
q('s138', 'charges for updating my NRI address')
q('s141', 'how is a HUF taxed on investments')
q('s050', 'why is my kite balance lower than my PIS balance, how do I add money to non-PIS, and can NRIs do intraday?')
q('s058', 'how often can I trade a GSM stage three stock, and how does the kite app code work on web login?')
q('s061', 'which income proofs work for F&O when converting NRI to resident, and what is the NRI joint account fee?')

st('s010', 1, 'An HUF address change requires a non-individual KYC form with the HUF seal and signature and photos of the Karta and co-parceners.')
st('s015', 1, 'A GTT order is rejected if there are not enough holdings of the stock in the demat account.')
st('s016', 2, 'Selling shares from holdings on the same day as an MTF buy should be avoided to keep the MTF position.')
st('s048', 0, 'If an NRI submits documents physically or gets them notarised while visiting India, Zerodha requires proof of physical presence.')
st('s048', 2, 'NRIs must submit income proof when opening an account because NRIs are Clients of Special Category (CSC).')
st('s049', 0, "A trust with registered KYC must submit the latest two years' balance sheet with the seal and signature of the authorised signatory or trustee.")
st('s052', 0, 'From January 1, 2027, BSE equity cash transaction charges are reduced from ₹375 to ₹300 per crore of turnover.')
st('s056', 0, 'When futures trade cheaper than the spot, the futures are said to be trading at a discount.')
st('s056', 2, 'The order book tracks all orders sent to the exchange, and the trade book tracks all trades.')
st('s058', 2, 'When logging in to Kite web, the second factor is the App Code shown on the logged-in Kite mobile app.')
st('s059', 0, 'An individual is an ultimate beneficiary of a society if the individual has 10% or more of its shareholding, capital or profits.')
st('s061', 3, 'An NRI joint account requires a ₹500 cheque to Zerodha Broking Limited for equity trading account opening charges.')
st('s065', 1, "Changing a partner requires the latest partnership deed signed by the partner or authorised signatory with the firm seal.")
st('s080', 1, "The trading account can be in the partnership firm's or private trust's name, but the demat account is in authorised individuals' names.")

# drop statement not asked by the query (E5 narrow)
drop = by['s073']['statements'].pop(2)
log.append(dict(source_id='s073', field='statement[2]', old=drop['text'], new=None, reason='not asked by query'))

# Intent labels. query_type describes the query, not the sampled source.
labels = {
 # ambiguous / underspecified: vague, one clearly best answer area
 's133':'ambiguous_underspecified','s135':'ambiguous_underspecified','s136':'ambiguous_underspecified',
 's138':'ambiguous_underspecified','s139':'ambiguous_underspecified','s141':'ambiguous_underspecified',
 's142':'ambiguous_underspecified','s090':'ambiguous_underspecified','s109':'ambiguous_underspecified',
 's044':'ambiguous_underspecified',
 # definition / concept
 's036':'definition_concept','s086':'definition_concept','s000':'definition_concept','s028':'definition_concept',
 # howto
 's094':'howto_procedure','s034':'howto_procedure','s046':'howto_procedure','s009':'howto_procedure',
 's079':'howto_procedure','s140':'howto_procedure',
 # troubleshooting
 's019':'troubleshooting','s127':'troubleshooting',
}
for sid, t in labels.items():
    old = by[sid].get('query_type_override')
    by[sid]['query_type_final'] = t
    log.append(dict(source_id=sid, field='query_type', old=old, new=t))

json.dump(ans, open('candidates_answerable_clean.json', 'w'), ensure_ascii=False, indent=1)
json.dump(log, open('phase3_cleanup_log.json', 'w'), ensure_ascii=False, indent=1)

srcs = {json.loads(l)['source_id']: json.loads(l) for l in open('sources.jsonl')}
def typ(a):
    return a.get('query_type_final') or a.get('query_type_override') or srcs[a['source_id']]['query_type']
print(collections.Counter(typ(a) for a in ans))
bad = 0
for a in ans:
    qw = len(a['query'].split())
    tot = sum(len(s['text'].split()) for s in a['statements'])
    if not 4 <= qw <= 25 or tot > 60 or any(len(s['text'].split()) > 30 for s in a['statements']):
        bad += 1; print('ISSUE', a['source_id'], qw, tot, a['query'])
print('issues', bad)
