"""Fast CI-friendly checks on the published aggregates. No raw customer data."""
import csv
import json
from math import isclose
from pathlib import Path

root = Path(__file__).resolve().parents[1]
data = json.loads((root/'dashboard/data.json').read_text(encoding='utf8'))
cells = data['cells']
audit = data['quality']
assert audit['raw'] == audit['duplicates']+audit['test']+audit['cancelled']+audit['refunds']+audit['delivered']
assert audit['calendar']==896 and audit['idle']==0
assert len(data['answers'])==12
with (root/'results/answers.csv').open(encoding='utf-8-sig') as f:
    table = list(csv.DictReader(f))
assert len(table)==12
for a,b in zip(data['answers'],table):
    assert a['answer']==b['answer'] and a['sql']==b['sql']
    assert a['sql'] in (root/'sql/answers.sql').read_text()
for path in ('reports/CFO-memo.pdf','reports/Zippto-Night-Owl.pdf'):
    assert (root/path).read_bytes().startswith(b'%PDF')
def compare(full,parts,keys):
    for field in keys:
        assert isclose(full[field],sum(r[field] for r in parts),abs_tol=0.0001),field

money=['orders','gmv','refund','fee','discount','on_time','rider','pack','revenue','fixed','cm']
for key,r in cells.items():
    geo,band,week,arm=key.split('|')
    assert 0<r['buyers']<=r['orders'] and 0<=r['repeat']<=100
    assert 0<=r['on_time']<=r['orders'] and r['gmv']>=r['refund']>=0
    assert isclose(r['revenue'],.22*(r['gmv']-r['discount'])+r['fee'],abs_tol=.00001)
    assert isclose(r['cm'],r['revenue']-r['rider']-r['pack']-r['fixed'],abs_tol=.00001)
    if week=='0':
        compare(r,[cells[f'{geo}|{band}|{i}|{arm}'] for i in range(1,9)],money)
    if arm=='All':
        compare(r,[cells[f'{geo}|{band}|{week}|{a}'] for a in ['free_delivery','control']],money+['buyers'])
    if band=='All':
        compare(r,[cells.get(f'{geo}|{b}|{week}|{arm}') for b in ['Day','Night']
                   if f'{geo}|{b}|{week}|{arm}' in cells],money)
    if geo=='All':
        compare(r,[cells[f'{g}|{band}|{week}|{arm}'] for g in set(data['stores'].values())],money)
    if geo in data['stores'].values():
        compare(r,[cells[f'{g}|{band}|{week}|{arm}'] for g,c in data['stores'].items()
                   if c==geo and f'{g}|{band}|{week}|{arm}' in cells],money)
night=cells['All|Night|0|All']
assert night['orders']==29343 and isclose(night['fixed'],2300*896)
assert cells['All|All|0|All']['orders']==audit['fact']
assert isclose(night['repeat'],100*audit['repeaters']/audit['night_buyers'])
assert sum(w['orders'] for w in data['study']['trend'])==night['orders']
print(f"PASS   {len(cells)} aggregate selections, all 12 queries, two PDF files and weekly totals.")
