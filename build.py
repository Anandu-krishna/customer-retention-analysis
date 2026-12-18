"""Run after prepare.py. Output is aggregate-only, with no buyer IDs."""
import sqlite3, json
from pathlib import Path
import pandas as pd
db=sqlite3.connect('local.db')
a=json.loads(Path('output/audit.json').read_text())
assert a['raw_rows']==sum(a[k] for k in ['overlap_removed','no_customer','cancel_or_nonpositive','eligible_lines'])
assert db.execute('select max(day) from days').fetchone()[0]>='2011-11-29'
df=pd.read_sql_query(Path('cohorts.sql').read_text(),db)
assert len(df)==16 and not df.duplicated(['cohort','market']).any()
assert all((df[x]<=df[y]).all() for x,y in zip(['d7','d14','d30','d60','d90'],['d14','d30','d60','d90','buyers']))
# Independent check using calendar differences and first dates in pandas.
days=pd.read_sql_query('select buyer,day from days',db,parse_dates=['day'])
days['first']=days.groupby('buyer').day.transform('min')
d=days[days['first'].between('2011-01-01','2011-08-31')]
gap=(d.day-d['first']).dt.days
assert d.buyer.nunique()==df.buyers.sum()
for h in [7,14,30,60,90]:
    assert d[gap.between(1,h)].buyer.nunique()==df['d'+str(h)].sum()
df.to_csv('output/cohorts.csv',index=False)
print(df.groupby('cohort').sum(numeric_only=True),df.groupby('market').sum(numeric_only=True),df.sum(numeric_only=True),sep='\n')

# Publish aggregates only. Recompute the entire curve, not just its endpoints.
from math import log1p
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, brier_score_loss
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
visits=pd.read_sql_query('select * from days order by buyer,day',db,parse_dates=['day'])
v=visits.groupby('buyer')
visits['lag_days']=(v.day.shift(-1)-visits.day).dt.days
first=visits[v.cumcount().eq(0)].copy()
first=first[first.day.between('2011-01-01','2011-08-31')].copy()
first['market']=first.country.eq('United Kingdom').map({True:'UK',False:'Other'})
first['cohort']=first.day.dt.strftime('%Y-%m')
first['again']=first.lag_days.between(1,90).astype(int)
curves={}
for key,g in [('All',first),*first.groupby('market')]:
    curve=[int(g.lag_days.between(1,t).sum()) for t in range(91)]
    curves[key]=[len(g),curve]
    part=df if key=='All' else df[df.market==key]
    assert len(g)==part.buyers.sum()
    for t in [7,14,30,60,90]:
        assert curve[t]==part[f'd{t}'].sum()
pd.DataFrame({k:c for k,(_,c) in curves.items()}).rename_axis('day').to_csv('output/curve.csv')
# At day 30 the frequency of the eligible reminder audience is one by definition.
# Use observed first-day spend and breadth only. No post-purchase information.
f=first[first.lag_days.gt(30)|first.lag_days.isna()].copy()
train=f.day.lt('2011-04-01')
test=f.day.ge('2011-07-01')
assert f.day[train].max()+pd.Timedelta(days=90)<f.day[test].min()
X=f[['gross','codes']].apply(lambda col:col.map(log1p))
y=f.again
model=make_pipeline(StandardScaler(),LogisticRegression(random_state=42)).fit(X[train],y[train])
pred=model.predict_proba(X[test])[:,1]
metrics={'train':int(train.sum()),'test':int(test.sum()),'auc':roc_auc_score(y[test],pred),
         'baseline':brier_score_loss(y[test],[y[train].mean()]*int(test.sum())),
         'model':brier_score_loss(y[test],pred)}
print(metrics)
Path('output/validation.json').write_text(json.dumps(metrics,indent=2))
# Snapshot across all identified buyers active in the trailing year.
rfm=pd.read_sql_query(Path('segments.sql').read_text(),db)
print(rfm)
rfm.to_csv('output/segments.csv',index=False)
assert rfm.buyers.sum()==visits[visits.day.between('2010-12-01','2011-11-30')].buyer.nunique()
payload=dict(rows=df.to_dict('records'),curves=curves,segments=rfm.to_dict('records'),model=metrics)
if Path('template.html').exists():
    page=Path('template.html').read_text(encoding='utf-8')
    page=page.replace('DATA_HERE',json.dumps(payload)).replace('SQL_HERE',Path('cohorts.sql').read_text())
    Path('index.html').write_text(page,encoding='utf-8')
