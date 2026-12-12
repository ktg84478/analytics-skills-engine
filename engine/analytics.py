import math
import numpy as np
import pandas as pd

class SkillError(ValueError): pass

def require(condition, message):
    if not condition: raise SkillError(message)

def number(s, name, nonnegative=True):
    n = pd.to_numeric(s, errors='coerce').astype(float)
    require(n.notna().all() and np.isfinite(n).all(), f'{name} contains missing or invalid numbers.')
    if nonnegative: require((n >= 0).all(), f'{name} must be nonnegative.')
    return n

def date(s):
    d = pd.to_datetime(s, errors='coerce', utc=True)
    require(d.notna().all(), 'Invalid date or timestamp.')
    return d.dt.floor('D')

def ratio(a,b): return float(a/b) if b else None

def reach(df,p):
    d = df[['hhid','channel']].dropna().astype(str)
    d = d[(d.hhid.str.strip()!='') & (d.channel.str.strip()!='')]
    groups = {k:set(g.hhid) for k,g in d.groupby('channel')}
    require(len(groups)>0 and len(groups)<=50,'Require 1–50 nonempty channels.')
    union = set().union(*groups.values())
    channels = []
    for k,s in groups.items():
        others = set().union(*(v for j,v in groups.items() if j!=k))
        channels.append({'channel':k,'unique_reach':len(s),'exclusive_reach':len(s-others)})
    pairs=[]
    a,b=p.get('baseline_channel'),p.get('comparison_channel')
    if a is not None or b is not None:
        require(a in groups and b in groups and a!=b,'Specify two different existing channels.')
        keys=[(a,b)]
    else: keys=[(a,b) for a in groups for b in groups if a!=b]
    for a,b in keys:
        x,y=groups[a],groups[b]; inc=len(y-x)
        pairs.append({'baseline':a,'comparison':b,'overlap':len(x&y),'incremental_reach':inc,'incremental_pct_of_baseline':ratio(inc,len(x)), 'incremental_pct_of_comparison':ratio(inc,len(y)),'jaccard':ratio(len(x&y),len(x|y))})
    return {'total_reach':len(union),'channels':channels,'comparisons':pairs,'excluded_rows':len(df)-len(d)}

def pacing(df,p):
    days=date(df.date); spend=number(df.spend,'spend')
    budget=float(p.get('budget',0)); require(math.isfinite(budget) and budget>0,'Provide a positive budget.')
    start=pd.to_datetime(p.get('start_date'),utc=True,errors='coerce'); end=pd.to_datetime(p.get('end_date'),utc=True,errors='coerce'); asof=pd.to_datetime(p.get('as_of_date'),utc=True,errors='coerce')
    require(all(pd.notna(x) for x in [start,end,asof]),'Provide start_date, end_date, as_of_date.')
    start,end,asof=(x.floor('D') for x in (start,end,asof)); require(start<=asof<=end,'As-of date must be within the flight.')
    mask=days.between(start,asof); require(mask.any(),'No spend records in observed flight window.')
    total_days=(end-start).days+1; elapsed=(asof-start).days+1; actual=float(spend[mask].sum()); expected=budget*elapsed/total_days
    return {'actual_spend':actual,'budget':budget,'expected_spend':expected,'pacing_index':ratio(actual,expected),'projected_spend':actual/elapsed*total_days,'remaining_budget':budget-actual,'elapsed_days':elapsed,'flight_days':total_days,'observed_days':int(days[mask].nunique()),'assumption':'Uniform daily budget; missing dates may be incomplete data.'}

def attribution(df,p):
    d=df[['conversion_id','channel','touch_timestamp','conversion_timestamp']].copy()
    require(d.notna().all().all(),'Conversion paths must not contain missing fields.')
    for k in ['touch_timestamp','conversion_timestamp']:
        d[k]=pd.to_datetime(d[k],utc=True,errors='coerce'); require(d[k].notna().all(),f'Invalid {k}.')
    require((d.groupby('conversion_id').conversion_timestamp.nunique()==1).all(),'Conflicting conversion timestamps.')
    window=int(p.get('lookback_days',30)); require(1<=window<=365,'lookback_days must be 1–365.')
    model=p.get('model','linear'); require(model in ('linear','last_touch'),'model must be linear or last_touch.')
    all_ids=d.conversion_id.nunique(); d=d[(d.touch_timestamp<=d.conversion_timestamp)&(d.touch_timestamp>=d.conversion_timestamp-pd.Timedelta(days=window))].drop_duplicates()
    if model=='last_touch': d=d[d.touch_timestamp==d.groupby('conversion_id').touch_timestamp.transform('max')]
    d=d.assign(credit=1/d.groupby('conversion_id').conversion_id.transform('size'))
    credits=d.groupby('channel').credit.sum(); attributed=int(d.conversion_id.nunique())
    require(abs(float(credits.sum())-attributed)<1e-6,'Credit conservation failed.')
    return {'model':model,'total_input_conversions':int(all_ids),'attributed_conversions':attributed,'unattributed_conversions':int(all_ids-attributed),'channel_credit':[{'channel':str(k),'credit':float(v)} for k,v in credits.items()],'assumption':'Observed converted paths only; not causal lift. Tied last touches share credit.'}

def daily(df,metric):
    values=number(df[metric],metric); s=values.groupby(date(df.date)).sum().sort_index()
    require(len(s)>0 and (s.index[-1]-s.index[0]).days<=3660,'Require data spanning no more than 10 years.')
    require(len(s)==(s.index[-1]-s.index[0]).days+1,'Missing daily dates; supply explicit zero rows when appropriate.')
    return s

def forecast(df,p):
    s=daily(df,'value'); horizon=int(p.get('horizon_days',14)); require(1<=horizon<=90,'horizon_days must be 1–90.'); require(len(s)>=28,'Require at least 28 contiguous daily observations.')
    # Honest one-step holdout comparison; no future data in prediction.
    actual=s.iloc[-14:]; seasonal=s.shift(7).iloc[-14:]; naive=s.shift(1).iloc[-14:]
    mae7=float((actual-seasonal).abs().mean()); mae1=float((actual-naive).abs().mean()); lag=7 if mae7<=mae1 else 1
    predicted=[float(s.iloc[-lag+i%lag]) for i in range(horizon)]
    return {'model':'seasonal_naive_7' if lag==7 else 'last_value','holdout_mae':{'seasonal_naive_7':mae7,'last_value':mae1},'holdout_days':14,'forecast':[{'date':(s.index[-1]+pd.Timedelta(days=i+1)).date().isoformat(),'value':v} for i,v in enumerate(predicted)],'assumption':'One-step backtest used for model selection; multi-step uncertainty not estimated.'}

def reach_contribution(df,p):
    """Exact Shapley allocation of the observed household coverage game."""
    for flag in ('rows_are_impressions','include_spend'):
        require(type(p.get(flag,False)) is bool,f'{flag} must be boolean.')
    h=df.hhid.astype('string'); c=df.channel.astype('string')
    valid_channel=c.notna() & c.str.strip().ne('').fillna(False)
    valid=h.notna() & h.str.strip().ne('').fillna(False) & valid_channel
    exposures=pd.DataFrame({'hhid':h[valid],'channel':c[valid]})
    pairs=exposures.drop_duplicates()
    require(not pairs.empty,'No valid household/channel exposures.')
    degree=pairs.groupby('hhid').size()
    pairs=pairs.assign(credit=1.0/pairs.hhid.map(degree))
    total=len(degree)
    channels=[]
    spend=None
    names=sorted(pairs.channel.unique())
    if p.get('include_spend',False):
        require('spend' in df.columns,'include_spend requires an additive spend column.')
        require(valid_channel.all(),'Spend efficiency requires a channel on every row.')
        spend=number(df.spend,'spend').groupby(c).sum()
        names=sorted(spend.index)
    require(len(names)<=50,'Require at most 50 channels.')
    for name in names:
        subset=pairs[pairs.channel==name]
        unique=len(subset)
        exclusive=int((subset.hhid.map(degree)==1).sum())
        shapley=float(subset.credit.sum())
        item={'channel':str(name),'unique_reach':unique,'exclusive_reach':exclusive,
              'shared_reach':unique-exclusive,'redundancy_fraction':ratio(unique-exclusive,unique),
              'shapley_reach':shapley,'shapley_share':ratio(shapley,total)}
        if spend is not None:
            cost=float(spend[name])
            item.update(spend=cost,shapley_households_per_1000_spend=ratio(shapley*1000,cost),
                        spend_per_shapley_household=ratio(cost,shapley))
        if p.get('rows_are_impressions',False):
            freq=exposures.loc[exposures.channel==name].groupby('hhid').size()
            item.update(known_household_impressions=int(freq.sum()),average_frequency=ratio(int(freq.sum()),unique))
        channels.append(item)
    allocated=math.fsum(x['shapley_reach'] for x in channels)
    require(math.isclose(allocated,total,rel_tol=1e-12,abs_tol=1e-8),'Shapley reconciliation failed.')
    result={'total_reach':total,'allocated_reach':allocated,'channels':channels,
            'multi_channel_households':int((degree>1).sum()),
            'multi_channel_fraction':ratio(int((degree>1).sum()),total),
            'channel_count_distribution':{str(k):int(v) for k,v in degree.value_counts().sort_index().items()},
            'known_household_rows':len(exposures),'excluded_rows':len(df)-len(exposures),
            'interpretation':'Exact allocation of observed deduplicated reach, not causal lift or marginal return from new spend.'}
    if spend is not None:
        result['total_spend']=float(spend.sum())
        result['spend_on_excluded_rows']=float(number(df.spend,'spend')[~valid].sum())
    if p.get('rows_are_impressions',False):
        freq=exposures.groupby('hhid').size()
        result['known_household_impressions']=int(freq.sum())
        result['average_frequency']=ratio(int(freq.sum()),total)
        result['frequency_distribution']={**{str(k):int((freq==k).sum()) for k in range(1,5)},'5+':int((freq>=5).sum())}
    return result

def anomaly(df,p):
    s=daily(df,'value'); window=int(p.get('window_days',28)); threshold=float(p.get('threshold',3.5)); require(7<=window<=90 and math.isfinite(threshold) and 1<=threshold<=20,'Invalid window_days or threshold.'); require(len(s)>window,'Not enough history for rolling window.')
    flags=[]; unscored=0
    for i in range(window,len(s)):
        hist=s.iloc[i-window:i]; median=float(hist.median()); mad=float((hist-median).abs().median()); current=float(s.iloc[i]);
        if mad==0:
            unscored+=1
            if current!=median: flags.append({'date':s.index[i].date().isoformat(),'value':current,'baseline':median,'robust_z':None,'reason':'zero_mad_change'})
        else:
            z=0.67448975*(current-median)/mad
            if abs(z)>=threshold: flags.append({'date':s.index[i].date().isoformat(),'value':current,'baseline':median,'robust_z':z,'reason':'threshold_exceeded'})
    return {'flag_count':len(flags),'flags':flags[-200:],'unscored_zero_mad_days':unscored,'window_days':window,'threshold':threshold,'assumption':'Trailing median/MAD baseline; no seasonal adjustment or multiple testing correction.'}

from .geo_incrementality import geo_incrementality

HANDLERS={'geo-incrementality':geo_incrementality,'reach':reach,'pacing':pacing,'attribution':attribution,'forecasting':forecast,'reach-contribution':reach_contribution,'anomaly-detection':anomaly}
