"""Checks/report additions based on the existing OWID snapshot and method."""
from pathlib import Path
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib import pyplot as plt
from fontTools.ttLib import TTCollection

ROOT=Path(__file__).resolve().parent
cols=['raw','c6','c7','c8','t6','t7','t8']
raw=pd.read_csv(ROOT/'owid_input_2countries.csv',parse_dates=['date']).rename(columns={'new_cases_per_million':'raw'})
assert not raw.duplicated(['country','date']).any()
countries=['South Korea','Japan']
cal=pd.MultiIndex.from_product([countries,pd.date_range('2021-12-18','2022-12-31')],names=['country','date'])
d=raw.set_index(['country','date']).reindex(cal).reset_index()
for n in [6,7,8]:
    for m,ctr in [('c',True),('t',False)]:
        d[f'{m}{n}']=d.groupby('country').raw.transform(lambda s:s.rolling(n,center=ctr,min_periods=n).mean())
a=d[['c8']].copy()
a['shifted']=d.groupby('country').t8.shift(-3)
np.testing.assert_allclose(a.c8,a.shifted,rtol=0,atol=1e-10,equal_nan=True)
print('PASS: centered 8(t) == trailing 8(t+3) on both countries’ date series, before normalization.')
d=d[d.date.dt.year.eq(2022)].copy()
d['dow']=d.date.dt.dayofweek
d['week']=d.date-pd.to_timedelta(d.dow,unit='D')
k=['country','week']
g=d.groupby(k)[cols]
avg=g.mean()
good=(g.count().eq(7)&avg.gt(0)).all(axis=1)
v=d.merge(avg.loc[good].add_suffix('_mean').reset_index(),on=k,validate='many_to_one')
assert v.groupby('country').week.nunique().eq(51).all()
v[cols]=100*v[cols]/v[[c+'_mean' for c in cols]].to_numpy()
p=v.groupby(['country','dow'])[cols].mean()
s=p.groupby('country').max()-p.groupby('country').min()
expected=pd.read_csv(ROOT/'results/period_comparison.csv').query('period=="Annual"').set_index('country')
np.testing.assert_allclose(s[cols],expected.loc[s.index,cols],atol=1e-10,rtol=0)
j=v[v.country.eq('Japan')&v.week.ge('2022-07-01')].copy()
j['segment']=np.where(j.week.lt('2022-09-26'),'before','after')
m=j.groupby(['segment','dow'])[['raw','c8','c6','c7']].mean()
counts=j.groupby('segment').week.nunique()
pool=j.groupby('dow')[['raw','c8','c6','c7']].mean()
np.testing.assert_allclose(pool,(m.loc['before']*counts['before']+m.loc['after']*counts['after'])/counts.sum(),rtol=0,atol=1e-10)
span=m.groupby('segment').max()-m.groupby('segment').min()
assert np.ptp(pool.c8) < span.c8.min()
print(m.round(3)); print(span.round(3)); print(span.c6/span.raw)
print(p.loc['South Korea'].round(3))
print('Japan before/after centered-8 demeaned signs:',np.sign(m.loc['before','c8']-100).to_list(),np.sign(m.loc['after','c8']-100).to_list())
p[['c6','c7','c8']].to_csv(ROOT/'results'/'centered_weekday_profile.csv')
ttc=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
if ttc.exists():
    f=ROOT/'NotoSansKR.otf'; TTCollection(ttc).fonts[1].save(f)
    font_manager.fontManager.addfont(f)
    plt.rcParams['font.family']=font_manager.FontProperties(fname=f).get_name()
else:
    plt.rcParams['font.family']=['Noto Sans CJK KR','Malgun Gothic','AppleGothic','DejaVu Sans']
fig, axs=plt.subplots(1,2,figsize=(6.64,1.69),sharey=True,dpi=300)
for i,(ax,c,label) in enumerate(zip(axs,countries,['한국','일본'])):
    for n,color,ls,mk in [(6,'#9A4400','--','s'),(7,'#006C7E','-','o'),(8,'#61419A','-.','^')]:
        ax.plot(range(7),p.loc[c,'c'+str(n)],label=f'중심 {n}일',color=color,ls=ls,marker=mk,ms=3.3,lw=1.35)
    ax.set_title(label,fontsize=10,pad=2)
    ax.set_xticks(range(7),list('월화수목금토일'),fontsize=8.7)
    ax.set_ylim(93.5,107.5);ax.set_yticks([95,100,105]);ax.tick_params(axis='y',labelsize=8.5)
    ax.axhline(100,color='#9CA4A9',lw=.8,zorder=0);ax.grid(axis='y',alpha=.18)
    ax.spines[['top','right']].set_visible(False)
axs[0].set_ylabel('지수',fontsize=9)
handles,labels=axs[0].get_legend_handles_labels()
fig.legend(handles,labels,loc='lower center',ncol=3,frameon=False,fontsize=8.6,bbox_to_anchor=(.5,-.038))
fig.subplots_adjust(left=.092,right=.986,bottom=.28,top=.87,wspace=.15)
fig.savefig(ROOT/'weekday_dual.png',facecolor='white')
