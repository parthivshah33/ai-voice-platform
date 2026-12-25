# Repair quotes that were copied from a link-stripped reading view.
# Replacement is the exact contiguous span of stored raw_markdown (including link markup) that renders as the quote.
import json, re

pages = {}
for l in open('/workspace/zerodha_rag/inputs/zerodha_crawled_pages.jsonl'):
    p = json.loads(l); pages[p['url']] = p

def norm(s):
    s = s.lower(); s = re.sub(r'[*_#>]', '', s); return re.sub(r'\s+', ' ', s).strip()

LINK = re.compile(r'!?\[([^\]]*)\]\([^)]*\)')

def stripped_with_map(raw):
    out = []; idx = []; pos = 0
    for m in LINK.finditer(raw):
        for i in range(pos, m.start()):
            out.append(raw[i]); idx.append(i)
        inner = m.group(1)
        base = m.start() + (2 if raw[m.start()] == '!' else 1)
        for j, ch in enumerate(inner):
            out.append(ch); idx.append(base + j)
        pos = m.end()
    for i in range(pos, len(raw)):
        out.append(raw[i]); idx.append(i)
    idx.append(len(raw))
    return ''.join(out), idx

def norm_with_map(s, src_idx):
    # lowercase, strip *_#>, collapse whitespace; map each output char to source index
    out = []; mp = []
    prev_space = True
    for i, ch in enumerate(s):
        if ch in '*_#>':
            continue
        if ch.isspace():
            if prev_space:
                continue
            out.append(' '); mp.append(src_idx[i]); prev_space = True
        else:
            out.append(ch.lower()); mp.append(src_idx[i]); prev_space = False
    while out and out[-1] == ' ':
        out.pop(); mp.pop()
    return ''.join(out), mp

log = []
ans = []
for i in range(1, 8):
    ans += json.load(open(f'gen_batch{i}.json'))

for a in ans:
    for st in a['statements']:
        raw = pages[st['url']]['raw_markdown']
        if norm(st['quote']) in norm(raw):
            continue
        if a['source_id'] == 's057' and st['quote'].startswith('Account opening'):
            new = "Account opening charges   | \n  * ₹500"
            assert new in raw
            log.append(dict(source_id=a['source_id'], old=st['quote'], new=new, reason='table markup; replaced with exact raw cell span'))
            st['quote'] = new
            continue
        stripped, idx = stripped_with_map(raw)
        ns, mp = norm_with_map(stripped, idx)
        q = norm(st['quote'])
        k = ns.find(q)
        if k < 0:
            log.append(dict(source_id=a['source_id'], old=st['quote'], new=None, reason='UNRESOLVED'))
            continue
        start = mp[k]
        end_char = mp[k + len(q) - 1]
        # extend end to include closing of a link if the match ends inside link text
        end = end_char + 1
        for m in LINK.finditer(raw):
            if m.start() < end <= m.end() and end < m.end():
                # if match consumed into the link text, include the whole link markup
                if m.start() + 1 <= end_char:
                    end = m.end()
        # if start is inside link markup (on '['), back up to '['
        for m in LINK.finditer(raw):
            if m.start() < start < m.end() and raw[m.start()] in '[!':
                inner_start = m.start() + (2 if raw[m.start()] == '!' else 1)
                if start >= inner_start and start == inner_start:
                    start = m.start()
        new = raw[start:end]
        ok = norm(new) in norm(raw) and len(new) <= 300
        log.append(dict(source_id=a['source_id'], old=st['quote'], new=new, ok=ok, reason='quote copied from link-stripped view; restored exact raw span'))
        if ok:
            st['quote'] = new

json.dump(ans, open('candidates_answerable_repaired.json', 'w'), ensure_ascii=False, indent=1)
json.dump(log, open('quote_repairs.json', 'w'), ensure_ascii=False, indent=1)
print('repairs', len(log), 'unresolved', sum(1 for x in log if x.get('new') is None), 'bad', sum(1 for x in log if x.get('ok') is False))
for x in log:
    print(x['source_id'], '|', (x['new'] or 'NONE')[:160].replace('\n', '\\n'))

bad = 0
for a in ans:
    for st in a['statements']:
        if norm(st['quote']) not in norm(pages[st['url']]['raw_markdown']) or len(st['quote']) > 300:
            bad += 1; print('STILL BAD', a['source_id'], st['quote'][:100])
print('remaining bad', bad)
