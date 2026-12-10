from pathlib import Path
import argparse
import math
import numpy as np
import pandas as pd

parser=argparse.ArgumentParser()
parser.add_argument('data',nargs='?',default='owid_input_2countries.csv')
parser.add_argument('--out',default='results')
args=parser.parse_args()
out=Path(args.out)
out.mkdir(parents=True,exist_ok=True)
countries=['South Korea','Japan']
windows=[6,7,8]
methods=['raw']+[f'{m}{n}' for m in ['c','t'] for n in windows]
key=['country','week']
required=['country','date','new_cases_per_million']
raw=pd.read_csv(args.data,usecols=required,parse_dates=['date'])
raw=raw.query('country in @countries and "2021-12-18" <= date <= "2022-12-31"')
assert not raw.duplicated(['country','date']).any()
assert raw.new_cases_per_million.dropna().ge(0).all()
calendar=pd.MultiIndex.from_product([countries,pd.date_range('2021-12-18','2022-12-31')],names=['country','date'])
days=(raw.set_index(['country','date']).reindex(calendar).reset_index()
      .rename(columns={'new_cases_per_million':'raw'}))
days['dow']=days.date.dt.dayofweek
days['week']=days.date-pd.to_timedelta(days.dow,unit='D')
zero_counts=days[days.date.dt.year.eq(2022)].groupby('country').raw.agg(
    days='size',available='count',zeros=lambda s:s.eq(0).sum())
def normalized(drop_zero=False):
    d=days.copy()
    if drop_zero: d['raw']=d.raw.mask(d.raw.eq(0))
    for m,center in [('c',True),('t',False)]:
        for n in windows:
            d[f'{m}{n}']=d.groupby('country').raw.transform(
                lambda s:s.rolling(n,min_periods=n,center=center).mean())
    d=d[d.date.dt.year.eq(2022)].copy()
    g=d.groupby(key)[methods]
    means=g.mean()
    good=(g.count().eq(7)&means.gt(0)).all(axis=1)
    valid=d.merge(means.loc[good].add_suffix('_mean').reset_index(),
                  on=key,how='inner',validate='many_to_one')
    valid[methods]=100*valid[methods]/valid[[m+'_mean' for m in methods]].to_numpy()
    assert np.allclose(valid.groupby(key)[methods].mean().to_numpy(),100)
    return valid
def profiles(x):
    return x.groupby('dow')[methods].mean().sort_index()
def spreads(x):
    return profiles(x).max()-profiles(x).min()
data=normalized()
if Path(args.data).name == 'owid_input_2countries.csv':
    assert data.groupby('country').week.nunique().to_dict()==dict.fromkeys(countries,51)
rows=[]
for c,x in data.groupby('country'):
    h2=x.week.ge('2022-07-01')
    post=x.week.ge('2022-09-26')
    for p,y in [('Annual',x),('H1',x[~h2]),('H2',x[h2]),('Pre Sep 26',x[~post]),
                ('H2 Pre Sep 26',x[h2&~post]),('From Sep 26',x[post])]:
        rows.append({'country':c,'period':p,'weeks':y.week.nunique(),**spreads(y)})
periods=pd.DataFrame(rows)
periods.to_csv(out/'period_comparison.csv',index=False)
# In pandas, an even centered window has one more position on the left.
probe=pd.Series(np.arange(30,dtype=float))
for n,offsets in {6:range(-3,3),7:range(-3,4),8:range(-4,4)}.items():
    expected=np.mean([15+k for k in offsets])
    assert probe.rolling(n,center=True).mean().iloc[15]==expected
# Fixed, additive weekday component proxy from the raw weekly-normalized profile.
theory=[]
for c,x in data.groupby('country'):
    p=profiles(x); s=p.raw.to_numpy()-100
    idx=(np.arange(7)+3)%7
    predicted={6:-s[idx]/6,7:np.zeros(7),8:s[idx]/8}
    for n,arr in predicted.items():
        actual=p[f'c{n}'].to_numpy()-100
        theory.append(dict(country=c,window=n,pred_range=np.ptp(arr),actual_range=np.ptp(actual),
                           expected_profile=';'.join(f'{a:.6f}' for a in arr),
                           observed_profile=';'.join(f'{a:.6f}' for a in actual)))
theory=pd.DataFrame(theory)
theory.to_csv(out/'theory.csv',index=False)
# Paired moving-block bootstrap of complete weeks, recomputing max minus min.
rng=np.random.default_rng(20261210)
records=[]
for c,x in data.groupby('country'):
    for p,y in [('Annual',x),('H2',x[x.week.ge('2022-07-01')])]:
        for m in ['c','t']:
            mat=y.sort_values(['week','dow'])[[m+str(n) for n in windows]].to_numpy().reshape(-1,7,3)
            k=len(mat)
            for l in [2,3,4]:
                starts=rng.integers(0,k-l+1,size=(10000,math.ceil(k/l)))
                ix=(starts[:,:,None]+np.arange(l)).reshape(10000,-1)[:,:k]
                distances=np.ptp(mat[ix].mean(axis=1),axis=1)
                obs=np.ptp(mat.mean(axis=0),axis=0)
                for j,n in [(0,6),(2,8)]:
                    lo,hi=np.quantile(distances[:,j]-distances[:,1],[.025,.975])
                    records.append((c,p,m,l,n,obs[j]-obs[1],lo,hi))
boot=pd.DataFrame(records,columns=['country','period','alignment','block_weeks','window_minus_7','difference','low_95','high_95'])
boot.to_csv(out/'bootstrap.csv',index=False)
# Each of 17 zeros: check first calendar day after zero vs the median of the
# same weekdays +/-7,14 days. Exclude zero comparators. Record 1.5x and 2x.
j=days.query('country=="Japan"').set_index('date').raw
jzero=j[j.eq(0)&(j.index.year==2022)]
zrows=[]
for day in jzero.index:
    t=day+pd.Timedelta(days=1)
    controls=j.reindex([t+pd.Timedelta(days=k) for k in [-14,-7,7,14]])
    eligible=controls[controls.gt(0)]
    val=j.get(t,np.nan); med=eligible.median()
    zrows.append((day,t,val,len(eligible),med,val/med))
z=pd.DataFrame(zrows,columns=['zero_day','next_day','next_value','n_comparators','neighbor_median','ratio'])
z['above_median']=z.ratio.gt(1)
z['spike_1_5x']=z.ratio.ge(1.5)
z['spike_2x']=z.ratio.ge(2)
z.to_csv(out/'japan_zero_day_checks.csv',index=False)
sensitivity=pd.DataFrame([{'country':c,'weeks':x.week.nunique(),**spreads(x)}
                          for c,x in normalized(True).groupby('country')])
sensitivity.to_csv(out/'zero_sensitivity.csv',index=False)
print(zero_counts.to_string());print(periods.round(3).to_string(index=False))
print(theory.iloc[:,:4].round(3).to_string(index=False))
print(boot.query('block_weeks==3 and alignment=="c"').round(3).to_string(index=False))
print(z.round(3).to_string(index=False))
print(z[['above_median','spike_1_5x','spike_2x']].sum());print('median ratio',z.ratio.median())
print(sensitivity.round(3).to_string(index=False))
