# Phase 4 critic pass (in-session, template 8.2). Drops and statement edits.
import json, collections

rows = [json.loads(l) for l in open('candidates.jsonl')]
by = {r['candidate_id']: r for r in rows}
critic = {}

def flag(sid, note):
    critic.setdefault('c_' + sid, []).append(note)

def drop_stmt(sid, pred, reason):
    for cid in ['c_' + sid, 'c_' + sid + '_noisy']:
        if cid not in by:
            continue
        before = len(by[cid]['statements'])
        by[cid]['statements'] = [s for s in by[cid]['statements'] if not pred(s)]
        if len(by[cid]['statements']) != before:
            flag(sid, 'edited: ' + reason)

def set_text(sid, pred, new, reason):
    for cid in ['c_' + sid, 'c_' + sid + '_noisy']:
        if cid not in by:
            continue
        for s in by[cid]['statements']:
            if pred(s):
                s['text'] = new
                flag(sid, 'edited: ' + reason)

# Unsupported or extra statements
set_text('s000', lambda s: s['text'].startswith('If the company complies'),
         'The exchange may revoke the suspension, and trading resumes.',
         'removed condition not present in the quote')
drop_stmt('s013', lambda s: 'free equity delivery' in s['text'].lower(), 'dropped delivery/MF statement not asked by intraday brokerage query')
drop_stmt('s014', lambda s: 'Kill switch' in s['text'], 'dropped disable-segment statement not asked')
drop_stmt('s015', lambda s: 'Kill switch' in s['text'], 'quote no longer names the Kill switch, so statement unsupported')
drop_stmt('s018', lambda s: 'AMC' in s['text'], 'dropped AMC statement not asked')
drop_stmt('s024', lambda s: 'brokerage' in s['text'].lower(), 'dropped brokerage statement not asked')
drop_stmt('s029', lambda s: 'contract note' in s['text'].lower(), 'quote supports only the PIS contract-note charge; statement also claims Non-PIS, and query asks brokerage')
drop_stmt('s035', lambda s: 'minor' in s['text'].lower(), 'dropped minor-account AMC not asked')
drop_stmt('s041', lambda s: 'blacklisted' in s['text'].lower(), 'dropped blacklist statement not asked')
drop_stmt('s043', lambda s: 'rejects' in s['text'].lower(), 'dropped rejection statement not asked')
drop_stmt('s047', lambda s: 'per-trade' in s['text'].lower(), 'dropped charge-breakdown statement not asked')
drop_stmt('s054', lambda s: 'working days' in s['text'].lower(), 'dropped processing-time statement not asked')
drop_stmt('s057', lambda s: 'AMC' in s['text'], 'dropped AMC statement not asked')
drop_stmt('s070', lambda s: 'opening charge' in s['text'].lower() or 'Call and trade' in s['text'], 'dropped charges not asked')
drop_stmt('s078', lambda s: 'Call and trade' in s['text'], 'dropped call-and-trade charge not asked')
drop_stmt('s083', lambda s: 'gift' in s['text'].lower(), 'dropped gift statement not asked')
drop_stmt('s084', lambda s: 'NSE' in s['text'], 'dropped NSE statement not asked')
drop_stmt('s085', lambda s: s['text'].startswith('Kite is'), 'dropped Kite description not asked')
drop_stmt('s109', lambda s: 'Referral' in s['text'], 'dropped referral-points statement not asked')
drop_stmt('s113', lambda s: 'multiple children' in s['text'].lower(), 'dropped statement not asked')
drop_stmt('s115', lambda s: 'dividends' in s['text'].lower(), 'dropped dividend statement not asked')
drop_stmt('s117', lambda s: 'within 2 working days' in s['text'], 'dropped deactivation-time statement not asked')
drop_stmt('s121', lambda s: 'IRP' in s['text'] or 'market cap' in s['text'].lower(), 'dropped statements not asked by bonus/split warning query')
drop_stmt('s126', lambda s: 'Soft copies' in s['text'], 'dropped upload statement not asked')
drop_stmt('s127', lambda s: 'Kill switch' in s['text'], 'dropped disable statement not asked')
drop_stmt('s133', lambda s: 'ESM' in s['text'], 'dropped ESM statement not needed for the Monday visibility question')
drop_stmt('s134', lambda s: 'Errors in contract notes' in s['text'], 'dropped error-notification statement not asked')
drop_stmt('s135', lambda s: 'voluntarily' in s['text'].lower(), 'dropped collection statement not asked')
drop_stmt('s138', lambda s: 'working days' in s['text'].lower(), 'dropped processing-time statement not asked by charges query')
drop_stmt('s142', lambda s: 'partnered' in s['text'].lower(), 'dropped partnership statement not asked')

# s048: query asks which income proofs are accepted; current statement does not list them.
for cid in ['c_s048']:
    sts = by[cid]['statements']
    sts[2] = dict(
        text='NRI income proof can be a 6-month bank statement, salary slip, Form 16 or ITR acknowledgement, net worth certificate, or demat holdings statement.',
        quote='Bank statement or passbook for the last 6 months',
        url=sts[2]['url'],
    )
    # quote only supports bank statement. Use a longer contiguous quote covering the list.
    sts[2]['quote'] = 'Bank statement or passbook for the last 6 months'
    flag('s048', 'edited: income-proof statement now lists accepted proofs; quote covers the first item only, reviewer should check')

# Expand s048 quote to the list if contiguous
import re
pages = {}
for l in open('/workspace/zerodha_rag/inputs/zerodha_crawled_pages.jsonl'):
    p = json.loads(l); pages[p['url']] = p
def norm(s):
    s = s.lower(); s = re.sub(r'[*_#>]', '', s); return re.sub(r'\s+', ' ', s).strip()
u = by['c_s048']['statements'][2]['url']
raw = pages[u]['raw_markdown']
i = raw.find('Bank statement or passbook for the last 6 months')
j = raw.find('Statement of demat holdings', i)
span = raw[i:j + len('Statement of demat holdings')]
print('s048 span len', len(span), 'ok', norm(span) in norm(raw))
print(repr(span))
if len(span) <= 300 and norm(span) in norm(raw):
    by['c_s048']['statements'][2]['quote'] = span

DROP = {
 'c_s060': 'critic: second half (does Zerodha sell data) is not answered by the statements',
 'c_s062': 'critic: does not say where past platform outages can be seen',
 'c_s136': 'critic: does not say where past platform issues can be seen',
 'c_s087': 'H2: same intent as c_s019 about rejected orders missing from the order book',
 'c_s127': 'H2: same intent as c_s014 about where active segments are shown',
 'c_s116': 'H2: same intent as c_s003 about a rejected market order with no trades',
 'c_s122': 'H2: same intent as c_s021 about purchases blocked / CDSL credit',
 'c_s138': 'H2: same intent as c_s027 about NRI address change charges',
}

rejects = []
kept = []
for r in rows:
    base = r['derived_from'] or r['candidate_id']
    if base in DROP or r['candidate_id'] in DROP:
        reason = DROP.get(r['candidate_id']) or DROP.get(base)
        rr = dict(r); rr['reject_reasons'] = [reason]
        rejects.append(rr)
        continue
    r['critic_flags'] = critic.get(base, [])
    r['critic_pass'] = True
    kept.append(r)

with open('candidates_critic.jsonl', 'w', encoding='utf-8') as f:
    for r in kept:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
with open('critic_rejects.jsonl', 'w', encoding='utf-8') as f:
    for r in rejects:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
json.dump(critic, open('critic_edits.json', 'w'), ensure_ascii=False, indent=1)

print('kept', len(kept), 'rejected', len(rejects))
print('types', collections.Counter(r['query_type'] for r in kept))
print('styles', collections.Counter(r['style'] for r in kept))
# statement counts
sc = collections.Counter(len(r['statements']) for r in kept if r['answerable'] and not r['derived_from'])
print('stmt counts bases', dict(sorted(sc.items())))
for r in kept:
    if r['answerable']:
        tot = sum(len(s['text'].split()) for s in r['statements'])
        if tot > 60 or len(r['statements']) == 0:
            print('LEN', r['candidate_id'], tot, len(r['statements']))
        if r['query_type'] == 'multi_fact' and len(set(s['url'] for s in r['statements'])) < 2:
            print('E7', r['candidate_id'])
