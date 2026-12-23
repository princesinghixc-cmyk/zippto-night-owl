"""Randomization, intent-to-treat effects, time interaction and forecast."""
import numpy as np
import pandas as pd
from scipy import stats

def analyze(q, out):
    people = q('SELECT * FROM users ORDER BY customer_id').df()
    t = (people.experiment_group == 'free_delivery').to_numpy()
    u = people.nights.to_numpy(float)
    day = people.days.to_numpy(float)
    ones = np.ones_like(u)
    buyer = (u>0).astype(float)
    rows = []

    # Delta-method influence values keep all orders from a user together.
    def effect(metric, y, x=ones):
        est, variances = [], []
        for mask in [~t,t]:
            a,b = np.asarray(y,dtype=float)[mask],np.asarray(x,dtype=float)[mask]
            theta = a.sum()/b.sum()
            v = ((a-theta*b)/b.mean()).var(ddof=1)/len(a)
            est.append(float(theta))
            variances.append(float(v))
        c,f = est
        se = sum(variances)**.5
        d = f-c
        r = dict(metric=metric,control=c,free_delivery=f,diff=d,low=d-1.96*se,high=d+1.96*se,
                 p=float(2*stats.norm.sf(abs(d)/se)))
        if min(c,f)>0:
            log_se = (variances[0]/c**2+variances[1]/f**2)**.5
            r.update(lift=100*(f/c-1), lift_low=100*(f/c*np.exp(-1.96*log_se)-1),
                     lift_high=100*(f/c*np.exp(1.96*log_se)-1))
        return r

    rows.extend([effect('Conversion (%)',buyer*100),effect('Orders / assigned user',u),
                 effect('Orders / buyer',u,buyer),effect('AOV',people.basket,u),
                 effect('CM / order',people.profit,u),effect('CM / assigned user',people.profit),
                 effect('Variable CM / assigned user',people.variable_profit),
                 effect('Day orders / assigned user',day),
                 effect('Day variable CM / user',people.daytime_profit),
                 effect('Combined variable CM / user',people.variable_profit+people.daytime_profit),
                 effect('Pre-launch orders / user',people.pre)])
    n = int(t.sum())
    chi, p = stats.chisquare([n,len(t)-n])
    city_counts = pd.crosstab(people.city,people.experiment_group)
    city_counts.to_csv(out/'balance.csv')
    city_p = stats.chi2_contingency(city_counts).pvalue
    a,b = people.pre[t],people.pre[~t]
    smd = (a.mean()-b.mean())/np.sqrt((a.var()+b.var())/2)
    balance = dict(free=n,control=int(len(t)-n),srm=float(p),chi=float(chi),city_p=float(city_p),smd=float(smd))

    weekly = q("""SELECT customer_id,wk,count(*) AS n FROM fact
                  WHERE band='Night' GROUP BY 1,2""").df()
    w = weekly.pivot(index='customer_id',columns='wk',values='n').reindex(
        index=people.customer_id,columns=range(1,9)).fillna(0).to_numpy(float)
    assert np.array_equal(w.sum(axis=1),u)
    trend = []
    for j in range(8):
        row = effect('Week '+str(j+1),w[:,j])
        row['orders'] = int(w[:,j].sum())
        trend.append(row)
    # Compare changes within each user, so both halves may be correlated.
    rows.append(effect('Late minus early / week',w[:,4:].mean(axis=1)-w[:,:4].mean(axis=1)))
    pd.DataFrame(rows).to_csv(out/'experiment.csv',index=False)
    pd.DataFrame(trend).to_csv(out/'weekly.csv',index=False)
    pd.DataFrame([balance]).to_csv(out/'randomization.csv',index=False)
    halo = q("""SELECT (nights>0) AS night_buyer,count(*) AS customers,avg(pre) AS baseline,
                 avg(days) AS post,avg(days-pre) AS change FROM users GROUP BY 1 ORDER BY 1""").df()
    halo.to_csv(out/'halo.csv',index=False)
    print(pd.DataFrame(rows).iloc[:,:7].round(6).to_string(index=False))
    print(balance,halo.to_string(index=False))
    print(pd.DataFrame(trend)[['orders','control','free_delivery','lift','lift_low','lift_high']])

    # Four rolling one-week origins. Benchmark simple level models on identical dates.
    totals = w.sum(axis=0)
    methods = {'Last week':lambda x:x[-1], 'Last 3 mean':lambda x:x[-3:].mean(),
               'Expanding mean':lambda x:x.mean()}
    scores = {key:float(np.mean([abs(fn(totals[:i])-totals[i]) for i in range(4,8)]))
              for key,fn in methods.items()}
    winner = min(scores,key=scores.get)
    point = round(float(methods[winner](totals)))
    # Scenario range from historical week-to-week movement. It has no coverage guarantee.
    spread = int(np.ceil(max(abs(np.diff(totals)))))
    forecast = dict(model=winner,mae=scores,point=point,low=max(0,point-spread),high=point+spread)
    weeks = pd.date_range('2026-11-23',periods=4,freq='7D')
    pd.DataFrame([dict(start=str(d.date()),model=winner,orders=point,low=forecast['low'],
                  high=forecast['high']) for d in weeks]).to_csv(out/'forecast.csv',index=False)
    print(forecast)
    return dict(balance=balance, effects=rows, trend=trend, halo=halo.to_dict('records'),forecast=forecast)
