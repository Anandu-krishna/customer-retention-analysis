"""Build a local customer-day table from the UCI workbook. Run from this folder."""
from pathlib import Path
from urllib.request import urlretrieve
from zipfile import ZipFile
import hashlib, sqlite3, json
import pandas as pd

file = Path('online_retail_II.xlsx')
if not file.exists():
    urlretrieve('https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip','uci.zip')
    with ZipFile('uci.zip') as z:
        z.extract(file.name)
assert hashlib.sha256(file.read_bytes()).hexdigest() == 'bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980', 'Check source version'
Path('output').mkdir(exist_ok=True)
audit, frames = {}, []
for i in (0,1):
    x = pd.read_excel(file,engine='calamine',sheet_name=i)
    x['day'] = pd.to_datetime(x.InvoiceDate).dt.strftime('%Y-%m-%d')
    assert x.day.notna().all()
    audit[f'sheet_{i+1}'] = [len(x),x.day.min(),x.day.max()]
    # Use the second sheet exclusively from its first day, avoiding December overlap.
    if i == 0:
        audit['overlap_removed'] = int((x.day >= '2010-12-01').sum())
        x = x[x.day < '2010-12-01']
    else:
        assert x.day.min()=='2010-12-01'
    frames.append(x)
x = pd.concat(frames,ignore_index=True)
audit['raw_rows'] = sum(audit[f'sheet_{i}'][0] for i in (1,2))
for label, keep in [
    ('no_customer',lambda d:d['Customer ID'].notna()),
    ('cancel_or_nonpositive',lambda d:~d.Invoice.astype(str).str.upper().str.startswith('C') & d.Quantity.gt(0) & d.Price.gt(0))]:
    good=keep(x)
    audit[label]=int((~good).sum())
    x=x[good]
audit['eligible_lines']=len(x)
# A second invoice on the same day is still a single shopping occasion.
x['gross']=x.Price*x.Quantity
days=x.groupby(['Customer ID','day'],as_index=False).agg(gross=('gross','sum'),country=('Country','first'),markets=('Country','nunique'),codes=('StockCode','nunique'))
days.loc[days.markets!=1,'country']='Mixed or unknown'
days=days.rename(columns={'Customer ID':'buyer'})
days['buyer']=days.buyer.astype(int)
audit['customer_days']=len(days)
audit['identified_buyers']=days.buyer.nunique()
with sqlite3.connect('local.db') as db:
    days.to_sql('days',db,index=False,if_exists='replace',chunksize=5000)
    db.execute('CREATE UNIQUE INDEX day_key ON days(buyer,day)')
Path('output/audit.json').write_text(json.dumps(audit,indent=2))
print(audit)
