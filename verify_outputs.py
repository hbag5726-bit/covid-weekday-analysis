import csv, math
from datetime import date, timedelta
from pathlib import Path
from statistics import mean
raw={}
for r in csv.DictReader(open('owid_input_2countries.csv')):
    raw.setdefault(r['country'],{})[date.fromisoformat(r['date'])]=float(r['new_cases_per_million'])
offs={'raw':[0],'c6':range(-3,3),'c7':range(-3,4),'c8':range(-4,4),'t6':range(-5,1),'t7':range(-6,1),'t8':range(-7,1)}
D=timedelta(days=1)
checks=list(csv.DictReader(open('results/period_comparison.csv')))
for r in checks:
    start=date(2022,1,3)
    weeks=[start+n*7*D for n in range(51)]
    before=lambda w:w<date(2022,7,1)
    before_policy=lambda w:w<date(2022,9,26)
    keep={'Annual':lambda w:True,'H1':before,'H2':lambda w:not before(w),
          'Pre Sep 26':before_policy,'H2 Pre Sep 26':lambda w:not before(w) and before_policy(w),
          'From Sep 26':lambda w:not before_policy(w)}[r['period']]
    weeks=[w for w in weeks if keep(w)]
    assert len(weeks)==int(r['weeks'])
    for m,k in offs.items():
        weekly=[]
        for w in weeks:
            v=[mean(raw[r['country']][w+(d+j)*D] for j in k) for d in range(7)]
            weekly.append([100*z/mean(v) for z in v])
        p=list(map(mean,zip(*weekly)))
        assert math.isclose(max(p)-min(p),float(r[m]),abs_tol=1e-10)
print('Independent cross-check passed for all 84 aggregate values across countries/periods.')
