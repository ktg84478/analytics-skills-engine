"""Paired geo budget experiments: planning and two-stage WLS measurement."""
import numpy as np
import pandas as pd

COLS = ['date','geo_id','geo_group','geo_block','spend','geo_outcome']

def _check(ok, message):
    if not ok:
        raise ValueError(message)

def _panel(df):
    d = df[COLS].copy()
    _check(not d.isna().any().any(), 'Missing geo-day fields; explicit zero rows required.')
    for k in ['geo_id','geo_group','geo_block']:
        d[k] = d[k].astype(str).str.strip()
        _check(d[k].ne('').all(), 'Blank geo assignment or block.')
    d['date'] = pd.to_datetime(d.date, errors='coerce', utc=True).dt.floor('D')
    _check(d.date.notna().all(), 'Invalid date.')
    for k in ['spend','geo_outcome']:
        d[k] = pd.to_numeric(d[k], errors='coerce').astype(float)
        _check(np.isfinite(d[k]).all() and (d[k]>=0).all(), 'Invalid nonnegative spend or outcome.')
    _check(not d.duplicated(['geo_id','date']).any(), 'Expected exactly one row per geo per day.')
    n = d.geo_id.nunique()
    _check(20 <= n <= 500 and n % 2 == 0, 'Require an even 20–500 geos (at least 10 pairs).')
    _check(1 <= (d.date.max()-d.date.min()).days <= 730, 'Expected at most 731 days.')
    _check(len(d)==n*((d.date.max()-d.date.min()).days+1), 'Incomplete geo-day panel.')
    _check((d.groupby('geo_id')[['geo_group','geo_block']].nunique()==1).all().all(), 'Assignment must be fixed across dates.')
    return d.sort_values(['geo_id','date'])

def _summarize(d, start, pre, test, cool):
    end = start + pd.Timedelta(days=pre+test+cool)
    test_start = start + pd.Timedelta(days=pre)
    test_end = test_start + pd.Timedelta(days=test)
    _check(start>=d.date.min() and end-pd.Timedelta(days=1)<=d.date.max(), 'Incomplete requested periods.')
    a=d[d.date.between(start,test_start,inclusive='left')].groupby('geo_id')[['spend','geo_outcome']].sum()
    b=d[d.date.between(test_start,test_end,inclusive='left')].groupby('geo_id').spend.sum()
    c=d[d.date.between(test_start,end,inclusive='left')].groupby('geo_id').geo_outcome.sum()
    g=d.groupby('geo_id')[['geo_group','geo_block']].first()
    x=g.join(a.rename(columns={'spend':'s0','geo_outcome':'y0'})).join(b.rename('s1')).join(c.rename('y1'))
    _check((x[['s0','y0']]>0).all().all(), 'Each geo needs positive baseline spend and outcome; no silent dropping.')
    return x

def _assign(x, rng):
    x=x.sort_values('y0',kind='stable').copy()
    z=np.zeros(len(x),dtype=int)
    z[2*np.arange(len(x)//2)+rng.integers(0,2,len(x)//2)]=1
    x['geo_group']=np.where(z==1,'treatment','control')
    x['geo_block']=[str(i//2+1) for i in range(len(x))]
    return x

def _wls(y, columns, weights):
    # Scale regressors to avoid unit-dependent condition numbers.
    X=np.column_stack([np.ones(len(y)),*columns]).astype(float)
    scale=np.max(np.abs(X),axis=0)
    _check((scale>0).all(), 'Zero-variation regression input.')
    A=X/scale*np.sqrt(weights)[:,None]
    b=np.asarray(y)*np.sqrt(weights)
    coef,_,rank,s=np.linalg.lstsq(A,b,rcond=None)
    _check(rank==X.shape[1] and s[0]/s[-1]<1e8, 'Rank-deficient or ill-conditioned regression.')
    return coef/scale

def _fit(x):
    t=x.geo_group.to_numpy()=='treatment'
    y0,y1,s0,s1=(x[k].to_numpy() for k in ['y0','y1','s0','s1'])
    c=_wls(s1[~t],[s0[~t]],1/s0[~t])
    cf=c[0]+c[1]*s0
    _check((cf>0).all(), 'Nonpositive modeled baseline spend.')
    delta=np.where(t,s1-cf,0)
    _check(delta.sum()>max(1e-8,1e-8*float(s1[t].sum())), 'No positive net incremental spend; budget increase not realized.')
    b=_wls(y1,[y0,delta],1/y0)
    return b,delta,cf

def _pairs(x):
    pairs=[]
    for _,g in x.groupby('geo_block',sort=True):
        _check(len(g)==2 and set(g.geo_group)=={'control','treatment'}, 'Each frozen block must contain one control and one treatment.')
        pairs.append(g)
    return pairs

def _measure(x,p,rng,pre,test,cool):
    for flag in ['randomization_confirmed','independent_outcome_confirmed','activation_validated']:
        _check(p.get(flag) is True, flag+' must be explicitly confirmed from experiment records.')
    pairs=_pairs(x)
    b,delta,cf=_fit(x)
    t=x.geo_group.to_numpy()=='treatment'
    ycf=b[0]+b[1]*x.y0.to_numpy()
    _check((ycf>0).all(), 'Nonpositive modeled outcome counterfactual.')
    inc=float(delta.sum()); baseline=float(ycf[t].sum()); effect=float(b[2]*inc)
    # Resample whole pairs and refit both stages; approximate superpopulation interval.
    draws=int(p.get('resamples',500))
    _check(200<=draws<=2000, 'resamples must be 200–2000.')
    boot=[]
    for _ in range(draws):
        sample=pd.concat([pairs[i] for i in rng.integers(0,len(pairs),len(pairs))])
        try:
            bb,dd,_=_fit(sample)
            boot.append([float(bb[2]),float(bb[2]*dd.sum())])
        except ValueError:
            continue
    _check(len(boot)>=0.95*draws, 'Too many invalid bootstrap fits; unstable measurement.')
    intervals=np.quantile(boot,[.025,.975],axis=0)
    # Independent randomized-assignment diagnostic: fixed pre-adjusted pair contrasts.
    contrasts=[]
    for g in pairs:
        adj=g.y1-g.y0*(test+cool)/pre
        contrasts.append(float(adj[g.geo_group=='treatment'].iloc[0]-adj[g.geo_group=='control'].iloc[0]))
    contrasts=np.array(contrasts)
    observed=float(contrasts.mean())
    signs=rng.choice([-1,1],size=(9999,len(pairs)))
    null=(signs*contrasts).mean(axis=1)
    pvalue=float((1+np.sum(np.abs(null)>=abs(observed)-1e-12))/(len(null)+1))
    kind=p.get('outcome_kind','conversions')
    _check(kind in ('conversions','revenue','other'), 'Invalid outcome_kind.')
    slope=float(b[2])
    return {'mode':'measure','outcome_kind':kind,'geo_count':len(x),'pair_count':len(pairs),
            'incremental_spend':inc,'treatment_actual_spend':float(x.s1[t].sum()),
            'treatment_counterfactual_spend':float(cf[t].sum()),
            'treatment_observed_outcome':float(x.y1[t].sum()),'treatment_model_counterfactual_outcome':baseline,
            'incremental_outcome':effect,'outcome_lift_fraction':effect/baseline,
            'incremental_response_per_dollar':slope,'response_per_dollar_ci95':intervals[:,0].tolist(),
            'incremental_outcome_ci95':intervals[:,1].tolist(),
            'incremental_roas':slope if kind=='revenue' else None,
            'incremental_cpa':1/slope if kind=='conversions' and slope>0 and intervals[0,0]>0 else None,
            'nonpositive_treatment_geo_count':int((delta[t]<=0).sum()),
            'paired_assignment_effect_per_geo':observed,'paired_assignment_randomization_p_value':pvalue,
            'bootstrap_valid_draws':len(boot),'bootstrap_requested_draws':draws,
            'inference':'Approximate paired bootstrap; sharp-null randomization test applies to assignment, not the spend slope.',
            'limitations':['Causal interpretation conditional on documented randomization, no interference, stable measurement and activation compliance.',
                           'Model-based incremental outcome is slope times net incremental spend, not observed minus fitted baseline.',
                           'Spend slope assumes approximately linear response and no assignment effect except through spend; not total campaign lift.']}

def _plan(d,p,rng,pre,test,cool):
    _check((d.geo_group=='unassigned').all() and (d.geo_block=='unassigned').all(), 'Planning requires unassigned group and block placeholders.')
    pct=float(p.get('spend_increase_fraction',.25))
    _check(np.isfinite(pct) and 0<pct<=2, 'spend_increase_fraction must be in (0,2].')
    latest=d.date.max()-pd.Timedelta(days=pre-1)
    x=_assign(_summarize(d,latest,pre,0,0).fillna(0),rng)
    # Baseline daily rate extrapolation; output planned, not forecast spend.
    budget=x.s0*test/pre
    assignment=[{'geo_id':str(i),'geo_block':str(x.loc[i,'geo_block']),'geo_group':str(x.loc[i,'geo_group']),
                 'baseline_test_budget':float(budget.loc[i]),
                 'incremental_test_budget':float(budget.loc[i]*pct if x.loc[i,'geo_group']=='treatment' else 0)}
                for i in x.index]
    # Non-overlapping historical pseudo experiments, excluding the final assignment baseline.
    length=pre+test+cool
    start=d.date.min(); errors=[]; windows=0
    while start+pd.Timedelta(days=length)<=latest:
        try:
            h=_summarize(d,start,pre,test,cool)
            for _ in range(40):
                a=_assign(h,rng)
                delta=np.where(a.geo_group=='treatment',a.s0*test/pre*pct,0)
                try:
                    b=_wls(a.y1.to_numpy(),[a.y0.to_numpy(),delta],1/a.y0.to_numpy())
                    errors.append(float(b[2]))
                except ValueError:
                    continue
            windows+=1
        except ValueError:
            pass
        start+=pd.Timedelta(days=length)
    half=float(np.quantile(np.abs(errors),.95)) if windows>=2 and len(errors)>=60 else None
    return {'mode':'plan','geo_count':len(x),'pair_count':len(x)//2,'assignment':assignment,
            'planned_incremental_spend':float(sum(a['incremental_test_budget'] for a in assignment)),
            'historical_placebo_windows':windows,'historical_placebo_fits':len(errors),
            'placebo_abs_slope_p95':half,
            'precision_note':'Historical placebo noise only; not calibrated power or a guaranteed confidence interval. Null if insufficient history.',
            'limitations':['Assignment is a proposal: freeze once before activation and record seed and inputs.',
                           'Budget forecast assumes unchanged baseline spend rate; validate inventory and pacing feasibility.']}

def geo_incrementality(df,p):
    mode=p.get('mode','measure')
    _check(mode in ('plan','measure'), 'mode must be plan or measure.')
    _check(p.get('geo_day_grain_confirmed') is True,'Confirm one independent geo-day row and aligned units.')
    pre,test,cool=(p.get(k,v) for k,v in [('pretest_days',28),('test_days',28),('cooldown_days',7)])
    _check(all(type(v) is int for v in [pre,test,cool]) and 7<=pre<=180 and 7<=test<=180 and 0<=cool<=90,'Invalid period lengths.')
    seed=p.get('seed',42)
    _check(type(seed) is int and 0<=seed<2**32,'Invalid integer seed.')
    d=_panel(df); rng=np.random.default_rng(seed)
    if mode=='plan':
        result=_plan(d,p,rng,pre,test,cool)
    else:
        start=pd.to_datetime(p.get('pretest_start'),utc=True,errors='coerce')
        _check(pd.notna(start),'Provide frozen pretest_start date.')
        result=_measure(_summarize(d,start.floor('D'),pre,test,cool),p,rng,pre,test,cool)
    result.update(seed=seed,pretest_days=pre,test_days=test,cooldown_days=cool)
    return result
