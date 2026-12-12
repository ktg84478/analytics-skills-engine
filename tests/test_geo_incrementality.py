import numpy as np
import pandas as pd
import pytest
from engine.geo_incrementality import geo_incrementality
from engine.models import RunRequest
from engine.service import execute

def panel():
    rows=[]
    for g in range(20):
        s=100+10*g
        y=200+3*g+g*g
        for day in range(21):
            test=7<=day<14
            treatment=g%2==1
            extra=.4*s if test and treatment else 0
            rows.append(dict(date=pd.Timestamp('2026-01-01')+pd.Timedelta(days=day),
                geo_id=str(g),geo_block=str(g//2),geo_group='treatment' if treatment else 'control',
                spend=s+extra,geo_outcome=y+2*extra))
    return pd.DataFrame(rows)

P=dict(geo_day_grain_confirmed=True,independent_outcome_confirmed=True,
       randomization_confirmed=True,activation_validated=True,pretest_start='2026-01-01',
       pretest_days=7,test_days=7,cooldown_days=7,resamples=200)

def test_known_slope():
    d=panel()
    r=geo_incrementality(d,P)
    assert r['incremental_response_per_dollar']==pytest.approx(2)
    assert r['incremental_outcome']==pytest.approx(2*r['incremental_spend'])
    assert r['incremental_cpa']==pytest.approx(.5)
    assert r['response_per_dollar_ci95']==pytest.approx([2,2])
    assert r==geo_incrementality(d.sample(frac=1,random_state=2),P)

@pytest.mark.parametrize('change',[{'randomization_confirmed':False},{'independent_outcome_confirmed':False},
                                  {'activation_validated':False},{'pretest_start':'2025-01-01'}])
def test_confirmations(change):
    with pytest.raises(ValueError): geo_incrementality(panel(),{**P,**change})

def test_bad_panel():
    d=panel()
    for x in [d.iloc[:-1],pd.concat([d,d.iloc[:1]]),d.assign(spend=-1),
              d.assign(geo_group='control'),d.assign(geo_outcome=0)]:
        with pytest.raises(ValueError): geo_incrementality(x,P)

def test_zero_differential():
    d=panel()
    d['spend']=d.groupby('geo_id').spend.transform('min')
    # Numerical residuals near zero must not be interpreted as a real first stage.
    with pytest.raises(ValueError): geo_incrementality(d,P)

def test_plan():
    d=panel().assign(geo_group='unassigned',geo_block='unassigned')
    p={**P,'mode':'plan'}
    r=geo_incrementality(d,p)
    a=pd.DataFrame(r['assignment'])
    assert len(a)==20 and (a.groupby('geo_block').geo_group.nunique()==2).all()
    assert a.incremental_test_budget.sum()==pytest.approx(r['planned_incremental_spend'])
    assert r['placebo_abs_slope_p95'] is None
    assert r==geo_incrementality(d.sample(frac=1,random_state=9),p)

def test_registry_execution():
    req=RunRequest(gcs_path='gs://test/data/geo.csv',skill='geo-incrementality',
                   parameters={'geo-incrementality':P})
    out=execute(req,panel(),{})
    assert out['results']['geo-incrementality']['status']=='ok'
    assert any(f['skill']=='geo-incrementality' for f in out['interpretation_context']['evidence_findings'])
    auto=execute(RunRequest(gcs_path='gs://test/data/geo.csv'),panel(),{})
    assert auto['results']['geo-incrementality']['status']=='skipped'
