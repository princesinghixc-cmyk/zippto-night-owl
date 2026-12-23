"""Independent v1.1 reconciliation. Requires only Python's standard library."""
import csv
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from math import isclose
import sys

ROOT = Path(__file__).resolve().parent
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent

def read(name):
    with (DATA / (name + '.csv')).open(newline='', encoding='utf-8-sig') as f:
        yield from csv.DictReader(f)

stores = {r['store_id']: r for r in read('stores')}
rider = {int(r['hour']): float(r['rider_cost_per_order']) for r in read('cost_rider_by_hour')}
rates = json.loads((DATA / 'cost_sheet.json').read_text())
groups = {r['customer_id']:r['experiment_group'] for r in read('experiment_assignment')}
arms = Counter(groups.values())
launch = datetime(2026, 9, 28)
stamp = Counter()
seen = set()
sales, refunds = {}, Counter()
for r in read('orders'):
    stamp['raw'] += 1
    stamp['utc'] += r['created_at'].endswith('Z')
    k = r['order_id']
    if k in seen:
        stamp['duplicates'] += 1
        continue
    seen.add(k)
    if r['is_test'] == 'True':
        stamp['test'] += 1
    elif r['status'] == 'REFUNDED':
        stamp['refunds'] += 1
        refunds[k.removesuffix('-R')] -= float(r['gmv'])
    elif r['status'] == 'DELIVERED':
        stamp['delivered'] += 1
        dt = datetime.fromisoformat(r['created_at'])
        if dt.tzinfo:
            dt = dt.replace(tzinfo=None) + timedelta(minutes=330)
        if dt >= launch:
            sales[k] = dt, r
    else:
        stamp['cancelled'] += 1

checks = defaultdict(Counter)
people, night_by_arm = Counter(), Counter()
active = set()
for k,(dt,r) in sales.items():
    store = r['store_id']
    city = stores[store]['city']
    cust = r['customer_id']
    band = 'Night' if dt.hour < 4 else 'Day'
    gmv = float(r['gmv'])
    net = (gmv-float(r['discount']))*rates['gross_margin_on_goods'] + float(r['delivery_fee'])
    if band == 'Night':
        people[cust] += 1
        night_by_arm[groups[cust]] += 1
        active.add((store,dt.date()))
        assert stores[store]['night_enabled'] == 'True'
    for level in (city, 'All'):
        b = checks[level,band]
        b['orders'] += 1
        b['gmv'] += gmv
        b['net_gmv'] += gmv-refunds[k]
        b['on_time'] += float(r['delivered_minutes']) <= int(r['promised_minutes'])
        b['refund'] += refunds[k]
        b['cm'] += net-rider[dt.hour]-rates['packaging_cost_per_order']
for store, r in stores.items():
    if r['night_enabled'] == 'True':
        for level in (r['city'],'All'):
            checks[level,'Night']['cm'] -= 56*rates['night_store_cost_per_store_per_night_inr']
print(stamp, 'active store-nights',len(active))
for level,b in sorted(checks.items()):
    print(level,dict(b),'margin/order',b['cm']/b['orders'])
freq = {g:night_by_arm[g]/n for g,n in arms.items()}
repeat = sum(n >= 2 for n in people.values()) / len(people)
print('Night repeat',repeat,'Frequency',freq,'Lift',freq['free_delivery']/freq['control']-1)
if '--profile' in sys.argv:
    sys.exit()
assert stamp == json.loads((ROOT/'results/audit_check.json').read_text())
with (ROOT/'results/economics.csv').open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == len(checks)
for r in rows:
    for key, value in checks[r['city'],r['band']].items():
        assert isclose(float(r[key]),value,abs_tol=0.00001), (r,key,value)
with (ROOT/'results/experiment.csv').open() as f:
    test = next(r for r in csv.DictReader(f) if r['metric']=='Orders / assigned user')
for g in arms:
    assert isclose(float(test[g]),freq[g],abs_tol=1e-9)
cube = json.loads((ROOT/'dashboard/data.json').read_text(encoding='utf8'))
night = cube['cells']['All|Night|0|All']
assert isclose(night['repeat'],repeat*100,abs_tol=0.00001)
for key,b in checks.items():
    cell = cube['cells']['|'.join([*key,'0','All'])]
    for metric in ('orders','cm','gmv','on_time','refund'):
        assert isclose(cell[metric],b[metric],abs_tol=.005), (key,metric)
print('PASS   Raw-file review agrees with SQL, experiment and dashboard.')
