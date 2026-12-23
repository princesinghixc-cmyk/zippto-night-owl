"""Build every checked-in result from the original Zippto v1.1 extract."""
import csv
import json
from pathlib import Path
import re
import sys
import duckdb
from experiment import analyze

ROOT = Path(__file__).resolve().parent
DATA = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT.parent
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
(ROOT / 'dashboard').mkdir(exist_ok=True)
con = duckdb.connect()
q = con.execute
q("SET threads=4")
q("SET preserve_insertion_order=false")
q("SET memory_limit='1400MB'")
def one(sql):
    return q(sql).fetchone()[0]

def write(name, obj):
    (OUT / name).write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')

def dump(name, sql):
    df = q(sql).df()
    df.to_csv(OUT/f'{name}.csv',index=False,float_format='%.10f')
    return df

for alias, filename in [('raw','orders'),('stores','stores'),('assignment','experiment_assignment'),
                        ('customers','customers'),('riders','riders'),('rider_rates','cost_rider_by_hour')]:
    options = (", types={'created_at':'VARCHAR','gmv':'DECIMAL(14,2)','discount':'DECIMAL(14,2)',"
               "'delivery_fee':'DECIMAL(14,2)'}") if alias=='raw' else ''
    q(f"CREATE TABLE {alias} AS SELECT * FROM read_csv(?,header=true,sample_size=-1{options})",
      [str(DATA/f'{filename}.csv')])
q("CREATE TABLE costs AS SELECT * FROM read_json_auto(?)",[str(DATA/'cost_sheet.json')])
q((ROOT/'sql/clean.sql').read_text(encoding='utf8'))

for table, key in [('assignment','customer_id'),('customers','customer_id'),('stores','store_id'),
                   ('riders','rider_id'),('rider_rates','hour'),('events','order_id')]:
    assert one(f'SELECT count(*)=count(DISTINCT {key}) FROM {table}'), table
assert one("SELECT count(*) FROM raw WHERE ends_with(created_at,'Z') != (source_system='legacy_pos')")==0
assert one('SELECT count(*) FROM normalized WHERE city IS NULL OR ist IS NULL')==0
assert one("SELECT count(*) FROM live WHERE (status='REFUNDED') != (gmv<0) OR status NOT IN ('CANCELLED','DELIVERED','REFUNDED')")==0
assert one("SELECT count(*) FROM refunds ANTI JOIN delivered USING(order_id)")==0
assert one("SELECT count(*) FROM delivered WHERE refund>gmv OR on_time IS NULL")==0
assert one("SELECT count(*) FROM delivered ANTI JOIN riders USING(rider_id)")==0
assert one("SELECT count(*) FROM assignment WHERE assigned_at<>DATE '2026-09-28'")==0
assert one("SELECT count(*) FROM users")==one("SELECT count(*) FROM assignment")==one("SELECT count(*) FROM customers")
assert one("SELECT count(*) FROM fact")==one("SELECT count(*) FROM delivered WHERE dt>=DATE '2026-09-28'")
assert one("SELECT count(*) FROM fact WHERE cm IS NULL OR wk NOT BETWEEN 1 AND 8")==0
assert one("SELECT count(*) FROM calendar")==56*one("SELECT count(*) FROM stores WHERE night_enabled")
assert abs(one("SELECT sum(spend) FROM calendar")-one("SELECT sum(fixed) FROM fact"))<.0001
assert one("SELECT count(*) FROM (SELECT city,wk,sum(spend) s FROM calendar GROUP BY 1,2) c FULL JOIN (SELECT city,wk,sum(fixed) f FROM fact GROUP BY 1,2) a USING(city,wk) WHERE s IS NULL OR f IS NULL OR abs(s-f)>.0001")==0

counts = {t:one('SELECT count(*) FROM '+t) for t in ('raw','events','live','delivered','refunds','fact')}
audit = dict(raw=counts['raw'], utc=one("SELECT count(*) FROM raw WHERE ends_with(created_at,'Z')"),
             duplicates=counts['raw']-counts['events'],test=counts['events']-counts['live'],
             cancelled=one("SELECT count(*) FROM live WHERE status='CANCELLED'"),
             refunds=counts['refunds'], delivered=counts['delivered'])
write('audit_check.json',audit)
quality = dict(**counts, **{k:v for k,v in audit.items() if k not in counts},
    exact=counts['raw']-one("SELECT count(*) FROM (SELECT DISTINCT * FROM raw)"),
    city_fixes=one("SELECT count(*) FROM raw r JOIN stores s USING(store_id) WHERE r.city<>s.city"),
    time_flips=one("""SELECT count(*) FROM raw WHERE ends_with(created_at,'Z') AND
          (hour(left(created_at,19)::TIMESTAMP)<4)<>(hour(left(created_at,19)::TIMESTAMP+INTERVAL '330 minutes')<4)"""),
    launch_flips=one("""SELECT count(*) FROM raw WHERE ends_with(created_at,'Z') AND
          left(created_at,19)::TIMESTAMP BETWEEN TIMESTAMP '2026-09-27 18:30' AND TIMESTAMP '2026-09-27 23:59:59'"""),
    idle=one('SELECT count(*) FROM calendar WHERE n=0'), calendar=one('SELECT count(*) FROM calendar'),
    night_buyers=one('SELECT count(*) FROM users WHERE nights>0'),repeaters=one('SELECT count(*) FROM users WHERE nights>=2'),
    fee_leaks=one("""SELECT count(*) FROM fact WHERE band='Night' AND
                  ((experiment_group='free_delivery' AND delivery_fee>0) OR (experiment_group='control' AND delivery_fee=0))"""),
    night_min=one("SELECT min(n) FROM calendar"),night_max=one("SELECT max(n) FROM calendar"))
write('quality.json',quality)
dump('city_labels',"SELECT r.city AS raw_label,s.city AS corrected,count(*) AS n FROM raw r JOIN stores s USING(store_id) GROUP BY 1,2 ORDER BY 2,1")
dump('calendar','SELECT * FROM calendar ORDER BY store_id,dt')
dump('economics','SELECT * FROM economics ORDER BY city,band')
dump('hourly',"SELECT city,band,hr,count(*) AS orders,avg(gmv) AS gmv,avg(discount) AS discount,avg(delivery_fee) AS fee,avg(revenue) AS revenue,avg(rider) AS rider,avg(pack) AS pack,avg(fixed) AS fixed,avg(cm) AS cm FROM fact GROUP BY 1,2,3 ORDER BY 1,3")
dump('fees',"SELECT experiment_group,delivery_fee,count(*) AS orders FROM fact WHERE band='Night' GROUP BY 1,2 ORDER BY 1,2")
print(quality)

# The same SQL strings are printed in the answer table and in the PDF.
questions = re.findall(r'^-- Q(\d+) \| (.*?)\n(.*?;)',(ROOT/'sql/answers.sql').read_text(),re.M|re.S)
assert len(questions)==12
answers = []
for num, label, sql in questions:
    rows = q(sql).fetchall()
    n = int(num)
    a = rows[0]
    if n in (1,10,11):
        value = f'{a[0]:,}'
    elif n in (3,8):
        value = f'{a[0]:.2f}%'
    elif n==12:
        value = f'Free {a[0]:.6f} | Control {a[1]:.6f} | Lift {a[2]:+.2f}%'
    else:
        value = ' | '.join(f'{c} {v:.2f}%' if n in (5,9) else f'{c} INR {v:,.2f}' for c,v in rows)
    answers.append(dict(number=n,question=label,answer=value,sql=sql))
    print(n,value)
with (OUT/'answers.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer = csv.DictWriter(f,fieldnames=answers[0])
    writer.writeheader()
    writer.writerows(answers)
study = analyze(q,OUT)

# Roll up each slice from its own customer counts. Averages of store repeat rates
# would count the same buyer twice. Build one geographic level at a time.
cells = {}
for level in ['city','store_id',"'All'"]:
    query = f"""
    WITH per_user AS (
      SELECT {level} AS geo, coalesce(band,'All') AS b, coalesce(wk,0) AS w,
         coalesce(experiment_group,'All') AS arm, customer_id, count(*) AS n,
         sum(gmv) AS g, sum(discount) AS d, sum(delivery_fee) AS fee, sum(refund) AS r,
         sum(on_time) AS t, sum(cm) AS p, sum(fixed) AS f, sum(rider) AS rider,
         sum(pack) AS pack, sum(revenue) AS rev
      FROM fact GROUP BY geo,customer_id,CUBE(band,wk,experiment_group)
    )
    SELECT geo,b,w,arm, sum(n)::INT AS orders,count(*) AS buyers,
        sum(g) AS gmv,sum(d) AS discount,sum(fee) AS fee,sum(r) AS refund,
        sum(t)::INT AS on_time, sum(p) AS cm,sum(f) AS fixed,
        sum(rider) AS rider,sum(pack) AS pack,sum(rev) AS revenue,
        100*avg((n>=2)::INT) AS repeat_pct
    FROM per_user GROUP BY 1,2,3,4 ORDER BY 1,2,3,4"""
    res = q(query)
    headers = [s[0] if s[0]!='repeat_pct' else 'repeat' for s in res.description][4:]
    for row in res.fetchall():
        key = '|'.join(map(str,row[:4]))
        cells[key] = {k:round(float(v),8) for k,v in zip(headers,row[4:])}
assert len(cells)>=5*3*9*3
stores = dict(q("SELECT store_id,city FROM stores ORDER BY store_id").fetchall())
payload = dict(cells=cells, stores=stores, answers=answers, study=study, quality=quality)
(ROOT/'dashboard/data.json').write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')
print(len(cells),'verified dashboard slices')
