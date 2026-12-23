"""Typeset the v1.1 decision memo and analysis. Narrative is for this snapshot."""
from pathlib import Path
import csv
import json
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit

ROOT = Path(__file__).resolve().parent
DEST = ROOT / 'reports'
DEST.mkdir(exist_ok=True)
data = json.loads((ROOT/'dashboard/data.json').read_text(encoding='utf8'))
study, answers = data['study'],data['answers']
effects = study['effects']
def read(name):
    with (ROOT/'results'/name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))
econ = read('economics.csv')
assert data['quality']['delivered']==316981 and data['quality']['fact']==173726
assert round(effects[1]['lift'],2)==14.85
for family,win,linux in [('Text','segoeui','DejaVuSans'),('Bold','segoeuib','DejaVuSans-Bold'),
                         ('Mono','consola','DejaVuSansMono')]:
    files = [Path('C:/Windows/Fonts')/(win+'.ttf'),Path('/usr/share/fonts/truetype/dejavu')/(linux+'.ttf')]
    pdfmetrics.registerFont(TTFont(family,str(next(p for p in files if p.exists()))))

W,H=A4
L=38
R=W-L
width=R-L
navy='#122339'
ink='#1A3046'
muted='#4E6477'
green='#066D5A'
lime='#B4F190'
pale='#E6F3EF'
gray='#F1F5F7'
coral='#AE382D'
white='#FFFFFF'
def box(x,top,w,h,color,rad=0):
    pdf.setFillColor(HexColor(color))
    pdf.roundRect(x,H-top-h,w,h,rad,stroke=0,fill=1)

def txt(x,y,s,size=10,font='Text',color=ink,align='left',limit=None):
    s=str(s)
    if limit: size=min(size,limit/max(.01,pdfmetrics.stringWidth(s,font,1)))
    pdf.setFont(font,size)
    pdf.setFillColor(HexColor(color))
    getattr(pdf,{'right':'drawRightString','center':'drawCentredString','left':'drawString'}[align])(x,H-y,s)
def para(y,s,size=10.7,x=L,w=width,lead=15.7,color=ink,font='Text'):
    lines=simpleSplit(s,font,size,w)
    for line in lines:
        txt(x,y,line,size,font,color)
        y+=lead
    return y
def title(y,s):
    txt(L,y,s,14,'Bold',navy)
    return y+20
def header(section,headline,deck):
    box(0,0,W,6,green)
    txt(L,33,'ZIPPTO   /   NIGHT OWL',10,'Bold',green)
    txt(R,33,section.upper(),9,'Bold',muted,'right')
    txt(L,74,headline,23,'Bold',navy,limit=width)
    return para(98,deck,10.8,color=muted)+15
def finish(n):
    box(L,797,width,.7,'#CBD8DE')
    txt(L,816,'ZIPPTO  /  v1.1     •     28 SEP – 22 NOV 2026     •     IST     •     INR',8.25,'Bold',muted)
    txt(R,816,f'{n:02d}    /    08' if n else 'CFO MEMO     /     1',8.5,'Bold',green,'right')
    pdf.showPage()
def note(y,label,s):
    lines=simpleSplit(s,'Text',10.4,width-28)
    h=36+len(lines)*15
    box(L,y,width,h,pale,7)
    txt(L+14,y+18,label,10.4,'Bold',green)
    para(y+35,s,10.4,L+14,width-28,15)
    return y+h+17
def table(y,cols,rows,weights,h=23,fs=9.6):
    widths=[width*a/sum(weights) for a in weights]
    for i,row in enumerate([cols]+rows):
        box(L,y,width,h,navy if i==0 else (gray if i%2 else white))
        x=L
        for j,(v,w) in enumerate(zip(row,widths)):
            col=white if not i else (coral if str(v).startswith('-') else ink)
            txt(x+7 if not j else x+w-7,y+h*.67,v,fs if i else fs-.2,
                'Bold' if i==0 or j==0 else 'Text',col,'right' if j else 'left',w-12)
            x+=w
        y+=h
    return y+17
def block(y,label,body):
    y=title(y,label)
    return para(y,body)+13
def check(y):
    assert y<797, f'Overflow ending at {y}'
def memo(n):
    box(0,0,W,191,navy)
    txt(L,34,'ZIPPTO    /    NIGHT OWL',10,'Bold',lime)
    txt(R,34,'DECISION MEMO     /     CFO',9.5,'Bold',white,'right')
    txt(L,80,'End blanket free delivery at night',26,'Bold',white,limit=width)
    para(108,'Restore the ₹25 fee. Keep a controlled pricing test in Bengaluru and review the cost of overnight staffing in Hyderabad and Gurugram before expanding.',12,L,width,17.5,white)
    txt(L,173,'DECISION WINDOW     /     EIGHT WEEKS FROM 28 SEPTEMBER 2026',9,'Bold',lime)
    for i,(v,label) in enumerate([('−₹6.32 lakh','Night contribution'),('+14.85%','Orders per user lift'),('−₹12.48','Variable CM impact / user')]):
        x=L+i*width/3
        txt(x,230,v,20,'Bold',navy)
        txt(x,247,label,9.6,'Text',muted)
    y=283
    for head,body in [
      ('The current network falls short of break-even',
       'Each of 29,343 night orders earned ₹48.71 before store costs. Staffing absorbed ₹70.23 per order, leaving a ₹21.52 loss. Day orders earned ₹97.17. Every city lost money at night, from ₹1.77 per order in Bengaluru to ₹52.14 in Hyderabad.'),
      ('The fee waiver bought frequency at a loss',
       'Assigned users placed 0.747 night orders with free delivery versus 0.650 in control. Forgone fees outweighed extra baskets. The offer reduced night contribution per assigned user by ₹12.48 before fixed costs (95% CI −₹14.16 to −₹10.80).'),
      ('The initial response did not last',
       'Order lift fell from 36.6% in week one to roughly zero in week eight. Conversion rose by only 0.35 percentage points (95% CI −0.43 to +1.14). Daytime orders showed no clear offset. A high repeat rate alone cannot establish habit formation.')]:
        y=block(y,head,body)
    y=note(y,'Operating decision','At the current basket and fee mix, a store needs about 47.2 orders per night to cover ₹2,300. The network averaged 32.7. Test a minimum basket for waived fees in Bengaluru. Expand only if incremental contribution per user and fully loaded local margin both clear zero.')
    y=block(y,'Risks to monitor','Restoring fees may reduce volume and spread fixed costs over fewer orders. Shared riders can shift delays between groups. Track weekly contribution, repeat purchase, on-time delivery and refunds against a randomized holdout. Review staffing separately from the offer.')
    check(y)
    finish(n)

pdf=Canvas(str(DEST/'CFO-memo.pdf'),pagesize=A4,invariant=1)
pdf.setTitle('Zippto Night Owl | CFO decision memo')
memo(0)
pdf.save()
pdf=Canvas(str(DEST/'Zippto-Night-Owl.pdf'),pagesize=A4,invariant=1)
pdf.setTitle('Zippto Night Owl | Night economics and the free-delivery experiment')
pdf.setAuthor('Night Owl analysis')
memo(1)
y=header('Data quality','From raw events to delivered orders','The extract covers 3 August to 22 November 2026. The first eight weeks provide a baseline. The last eight weeks determine the operating decision.')
y=table(y,['Step','Before','Affected','After'],[
 ['Normalize UTC stamps','340,249','102,224','340,249'],['Map city from store','340,249','102,359','340,249'],
 ['Drop duplicate events','340,249','3,702','336,547'],['Exclude tests','336,547','900','335,647'],
 ['Exclude cancellations','335,647','8,661','326,986'],['Set aside refunds','326,986','10,005','316,981'],
 ['Retain launch period','316,981','143,255','173,726']],[2.2,1,1,1],24)
y=block(y,'The clock changes the answer','A trailing Z identifies UTC. Add 330 minutes to those timestamps and keep local app timestamps as recorded. Without conversion, 17,710 raw rows change day or night classification and 201 cross the launch boundary. Use 00:00 inclusive to 04:00 exclusive in IST.')
y=block(y,'Normalize first, then deduplicate','Store ID resolves 13 raw labels to four cities, including BLR, Bombay, Gurgaon and Hyd. Only 1,133 duplicates match byte-for-field. Another 2,569 differ in representation. After correcting city and time, DISTINCT leaves a single record per event ID. A uniqueness assertion stops the build on conflicting versions.')
y=block(y,'Keep the refund attached to the purchase','Strip the final -R from each refund ID, sum the negative GMV as a positive refund amount and join it to the delivered sale. All 10,005 match. The original order supplies the date, band and city. Refunded deliveries stay in the order count. Net GMV subtracts each refund once.')
y=note(y,'Reconciliation','The 102,224 UTC count includes duplicates, test rows, cancellations and refund events. The two normalization counts overlap. Later rows show sequential exclusions. See results/city_labels.csv and sql/clean.sql for detail.')
check(y)
finish(2)

y=header('Unit economics','Store costs turn night margin negative','Amounts below are rupees per delivered order. Revenue equals 22% of GMV after discount, plus the collected delivery fee. Contribution deducts rider, packaging and night store costs.')
rows=[]
for r in sorted(econ,key=lambda r:(r['band'],r['city']),reverse=False):
    n=int(r['orders'])
    rows.append([r['city']+' / '+r['band'],f'{n:,}']+[f"{float(r[k])/n:.2f}" for k in ['gmv','discount','fee','revenue','rider','pack','fixed','cm']])
y=table(y,['City / band','Orders','GMV','Disc.','Fee','Rev.','Rider','Pack','Store','CM'],rows,[2.65,1.15,1.13,.92,.88,1.08,.95,.85,1.0,1.02],22.5,8.8)
y=block(y,'A full calendar captures every bill','Sixteen enabled stores × 56 dates × ₹2,300 gives ₹20,60,800. The calendar includes 896 rows. None were empty, with 10 to 66 orders per store-night. Each order carries its own store-night bill divided by that night’s delivered orders. Day orders carry no night cost.')
y=block(y,'Why allocation matters','At ₹58 per rider trip and ₹7 for packaging, overnight variable contribution totals ₹14,29,286. The store bill leaves a loss of ₹6,31,513. A network-wide flat allocation leaves the total unchanged but shifts costs from sparse stores to busy ones. Low-volume cities would look healthier than they are.')
y=note(y,'Refund sensitivity','The cost sheet defines revenue on discounted GMV. Refunds enter net GMV and the refund rate separately. Subtracting a further 22% of refunded GMV from contribution would move night CM from −₹21.52 to −₹24.36 and day CM from ₹97.17 to ₹94.88 per order.')
y=para(y,'Rider rates are ₹58 from midnight to 04:00, ₹42 from 04:00 to 06:00 and 22:00 to midnight, and ₹34 otherwise. See results/hourly.csv for the hourly detail.',10,color=muted)
check(y)
finish(3)

y=header('Experiment','More frequent orders, lower contribution','Intent-to-treat comparison across 42,000 assigned customers. The table shows free delivery minus control over eight weeks. Monetary rows use INR. Conversion differences use percentage points.')
def pval(p):
    return '<0.001' if p<.001 else f'{p:.3f}'
def effect_table(y,rs):
    rows=[]
    for r in rs:
        p=4 if 'Orders / assigned' in r['metric'] or 'Late minus' in r['metric'] else 3
        rows.append([r['metric'],*[f'{r[k]:.{p}f}' for k in ['control','free_delivery','diff']],
              f"{r['low']:.{p}f} to {r['high']:.{p}f}",pval(r['p'])])
    return table(y,['Outcome','Control','Free','Change','95% CI of change','p'],rows,[3,1.12,1.12,1.15,2.16,.84],24,9.1)
y=effect_table(y,effects[:7])
y=block(y,'Assignment and exposure checks','Control has 20,902 users and treatment has 21,098. A 50/50 sample-ratio test gives χ² = 0.915, p = 0.339. City mix gives p = 0.492. Prior orders averaged 3.414 and 3.408, standardized difference −0.002. All 13,589 control night deliveries carried ₹25. All 15,754 treatment deliveries carried zero fee.')
y=block(y,'Use the right denominator','Count each assigned user, including zeros, for conversion, frequency and user margin. AOV divides total GMV by orders. Orders per buyer describe the selected set who bought. The frequency lift was 14.85% (95% CI 10.09% to 19.83%). The conversion and AOV intervals both include zero.')
y=block(y,'How uncertainty was calculated','For a ratio R = sum(Y) / sum(X), use one contribution (Y − R × X) / mean(X) per customer. Divide its sample variance by arm size, then add arm variances for the difference. Use two-sided normal tests and 1.96 standard errors for 95% intervals. Relative lift uses a log-ratio interval.')
y=note(y,'Which margin informs pricing?','Allocated CM per user fell ₹19.17. Busier users absorb more of the same store bill. Holding staffing fixed, the relevant incremental loss is ₹12.48 per assigned user. Store-level economics still need to cover the entire bill.')
check(y)
finish(4)

y=header('Durability and spillovers','The early lift faded','Night orders per assigned user, free delivery relative to control. Vertical ranges show pointwise 95% confidence intervals. The final two intervals include zero.')
def yy(v):
    return y+133-2.49*v
for v in [0,20,40]:
    txt(L,yy(v)+3,str(v)+'%',9,'Text',muted)
    box(L+29,yy(v),width-30,.7,'#B8C8CE')
for i,r in enumerate(study['trend']):
    x=L+52+i*62
    lo,hi,mid=map(yy,[r['lift_low'],r['lift_high'],r['lift']])
    box(x-1,hi,2,lo-hi,'#70A99B')
    pdf.setFillColor(HexColor(green))
    pdf.circle(x,H-mid,3.8,fill=1,stroke=0)
    txt(x,hi-6,f"{r['lift']:.1f}%",9.4,'Bold',green,'center')
    txt(x,y+173,f'W{i+1}',9,'Bold',muted,'center')
y+=204
y=block(y,'A within-user check for novelty','Compare each customer’s average weekly orders in weeks 5–8 with weeks 1–4, then difference the changes across arms. The incremental effect shrank by 0.0119 orders per user per week (95% CI −0.0159 to −0.0079, p < 0.001). The profile is consistent with novelty. Other changes over time could contribute.')
y=title(y,'Does daytime demand make up for the loss?')
y=effect_table(y,effects[7:10])
y=para(y,'Night buyers placed 3.439 day orders versus 3.437 for others. Before launch, these groups averaged 3.454 and 3.399. Comparing buyers mixes selection with behavior. Random assignment shows an uncertain +0.033 day orders per user. Combined variable contribution still fell ₹7.47 per user.')+15
y=note(y,'How the result could be wrong','Users in both arms share riders and stores. Congestion may spill across assignments. Multiple accounts could blur exposure. Allocated margins share a fixed bill, so user-level intervals may understate dependence. Weekly tests are exploratory and unadjusted. A store-level switchback can test spillovers.')
check(y)
finish(5)

y=header('Planning and AI judgment','Plan for about 14,150 night orders','This four-week forecast assumes unchanged pricing, assignment mix and capacity. Use it as a baseline when planning a fee change.')
y=table(y,['Week beginning','Low scenario','Base orders','High scenario'],[[d,'3,307','3,538','3,769'] for d in ['23 Nov 2026','30 Nov 2026','07 Dec 2026','14 Dec 2026']]+[['Four weeks','13,228','14,152','15,076']],[1.6,1,1,1],24)
y=block(y,'A small backtest favors the latest week','The eight launch weeks recorded 3,946, 3,766, 3,791, 3,560, 3,538, 3,637, 3,567 and 3,538 orders. At each of four origins, predict the next week using only earlier weeks. The last observed week had mean absolute error of 55 orders, versus 57.25 for the last-three mean and 149.68 for the expanding mean.')
y=block(y,'What the range means','The largest observed weekly change was 231 orders. Adding and subtracting that swing gives a staffing scenario. Four backtests cannot validate a four-week prediction interval, holiday seasonality or the effect of changing prices. Update weekly and track errors after any policy change.')
y=title(y,'AI judgment and audit trail')
y=para(y,'AI assisted with data profiling, DuckDB queries, user-level inference, dashboard code and report drafting. A separate standard-library script read the original CSV files, retained one row per event ID, converted timestamps and charged each enabled store for all 56 nights. It checked the resulting counts, economics, repeat and arm frequencies against the main pipeline.')+12
y=note(y,'A concrete AI correction','The AI playbook described linking refunds by order ID. A direct equality join would miss all 10,005 refund events because their IDs end in -R. A raw-file check also found no exact timestamp matches across the pairs. Removing only the final suffix and joining to the original delivery recovered every refund.')
y=para(y,'The dashboard’s question box uses fixed metric lookups. Every answer names its scope. It has no open-ended database access. The next two pages reproduce the exact SQL used for the twelve answers.',10.3,color=muted)
check(y)
finish(6)

for part in range(2):
    y=header('Answer table','Business questions '+('1–6' if part==0 else '7–12'),'Queries run after sql/clean.sql. The fact table contains cleaned deliveries since launch. The users table includes all assignments. The raw table preserves original timestamp text.')
    for r in answers[6*part:6*part+6]:
        txt(L,y,f"Q{r['number']}    {r['question']}",11.5,'Bold',navy)
        y+=16
        y=para(y,r['answer'].replace('INR ','₹'),10.2,lead=13.7,color=green,font='Bold')+2
        lines=r['sql'].splitlines()
        box(L,y,width,10.2*len(lines)+11,gray,4)
        for line in lines:
            txt(L+9,y+12,line,8.6,'Mono',ink,limit=width-18)
            y+=10.2
        y+=32
    check(y-15)
    finish(7+part)
pdf.save()
print('Report and single-page memo saved.')
