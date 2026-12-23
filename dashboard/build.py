
import pandas as pd
import json, zipfile, io
from pathlib import Path
import sys
paths = sys.argv[1:] or list(Path('.').glob('*zippto_night_owl*v1.1*.zip'))
if paths:
    z = zipfile.ZipFile(paths[0])
else:
    raise SystemExit('Pass the v1.1 ZIP path as an argument.')
def read(name):
    return pd.read_csv(z.open(name + '.csv'))
o = read('orders')
stores = read('stores').set_index('store_id')
users = read('customers').set_index('customer_id')
groups = read('experiment_assignment').set_index('customer_id')
riders = read('riders').set_index('rider_id')
rates = read('cost_rider_by_hour').set_index('hour').rider_cost_per_order
cost = json.load(z.open('cost_sheet.json'))
print(cost['notes'])
print(groups.experiment_group.value_counts())
print('Raw rows',len(o), 'Exact extra copies',o.duplicated().sum())
print(o.status.value_counts())
print(o.isna().sum().loc[lambda s:s>0])


utc = o.created_at.str.endswith('Z')
assert utc.eq(o.source_system.eq('legacy_pos')).all()
t = pd.to_datetime(o.created_at.where(~utc), format='%Y-%m-%d %H:%M:%S')
t.loc[utc] = pd.to_datetime(o.loc[utc,'created_at'],utc=True).dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
o['ist'] = t
city = o.store_id.map(stores.city)
assert city.notna().all() and t.notna().all()
print('UTC converted',utc.sum(), 'City labels corrected',o.city.ne(city).sum())
print(o.groupby(['city',city.rename('standard')]).size())
o['city'] = city
d = o.drop(columns=['created_at','source_system']).drop_duplicates()
print('After normalization and deduplication',len(d),'remaining repeated IDs',d.order_id.duplicated().sum())
assert d.order_id.is_unique
print('Test rows excluded',d.is_test.sum())
d = d.loc[~d.is_test].copy()
print('After excluding tests',len(d))
print(d.status.value_counts())
print('Missing delivery times by status',d.loc[d.delivered_minutes.isna(),'status'].value_counts())
print('Unknown customer, rider IDs',(~d.customer_id.isin(users.index)).sum(),(~d.rider_id.isin(riders.index)).sum())


r = d[d.status.eq('REFUNDED')].copy()
r.index = r.order_id.str.replace(r'-R$', '',regex=True)
a = d[d.status.eq('DELIVERED')].copy()
print('Unmatched refunds', (~r.index.isin(a.order_id)).sum())
assert r.gmv.lt(0).all() and r.index.is_unique
a['refund'] = a.order_id.map(r.gmv).fillna(0)
a['hour'] = a.ist.dt.hour
a['date'] = a.ist.dt.normalize()
a['night'] = a.hour.lt(4)
a['group'] = a.customer_id.map(groups.experiment_group)
print('Delivered orders',len(a),'matched refunds',a.refund.lt(0).sum())
print('Date range',a.date.min(),a.date.max())
print('First night',a.loc[a.night,'date'].min())


launch = pd.Timestamp(groups.assigned_at.unique().item())
dates = pd.date_range(launch,a.date.max())
enabled = stores.index[stores.night_enabled]
nights = pd.MultiIndex.from_product([enabled,dates],names=['store_id','date'])
counts = a[a.night].groupby(['store_id','date']).size()
assert counts.index.isin(nights).all()
idle = nights.difference(counts.index)
fee = cost['night_store_cost_per_store_per_night_inr']
a['net_revenue'] = (a.gmv + a.refund - a.discount)*cost['gross_margin_on_goods'] + a.delivery_fee
a['rider_cost'] = a.hour.map(rates)
assert a.rider_cost.notna().all()
a['store_cost'] = 0.0
night = a[a.night]
a.loc[a.night,'store_cost'] = fee / night.groupby(['store_id','date']).order_id.transform('size')
a['margin'] = a.net_revenue - a.rider_cost - cost['packaging_cost_per_order'] - a.store_cost
print('Enabled stores, nights, idle store-nights',len(enabled),len(dates),len(idle))
print('Total night store cost',fee*len(nights))
assert abs(a.store_cost.sum()+fee*len(idle)-fee*len(nights))<0.01
post = a[a.date.ge(launch)].copy()
post['band'] = post.night.map({True:'00–04',False:'04–24'})
out = Path(__file__).resolve().parent
post['period'] = post.night.map({True:'Night',False:'Day'})
post['ontime'] = post.delivered_minutes.le(post.promised_minutes)
post['contribution'] = post.margin - post.refund*cost['gross_margin_on_goods']
post['net'] = post.gmv+post.refund
daily = post.groupby(['date','city','period']).agg(orders=('order_id','size'),gmv=('gmv','sum'),net=('net','sum'),ontime=('ontime','sum'),margin=('contribution','sum'))
for store,date in idle:
    key = (date,stores.at[store,'city'],'Night')
    if key not in daily.index:
        daily.loc[key,:] = 0
    daily.loc[key,'margin'] -= fee
daily.sort_index().to_csv(out/'daily.csv',float_format='%.6f')
# Count every assigned customer, including those with no night deliveries.
y = post[post.night].groupby('customer_id').size().reindex(groups.index,fill_value=0)
assert groups.index.is_unique and y.sum()==post.night.sum()
ab = y.groupby(groups.experiment_group).agg(['size','sum','mean','var'])
ab['buyers'] = y.gt(0).groupby(groups.experiment_group).sum()
ab.to_csv(out/'experiment.csv')
f,c=ab.loc['free_delivery'],ab.loc['control']
diff=f['mean']-c['mean']
se=(f['var']/f['size']+c['var']/c['size'])**.5
print(ab, diff, diff-1.96*se,diff+1.96*se)
print(daily.groupby('period').sum())
