"""Inactive experimental estimator; not part of the deployed handler registry."""
import math
from engine.analytics import require, number, ratio

def incrementality(df,p):
    d=df[['unit_id','group','outcome']].copy(); require(d.notna().all().all(),'Missing experiment values.')
    require(not d.unit_id.duplicated().any(),'Require one outcome per randomized unit.')
    d['outcome']=number(d.outcome,'outcome',False); require(set(d.group)=={'treatment','control'},'Groups must be treatment and control.')
    t=d.loc[d.group=='treatment','outcome']; c=d.loc[d.group=='control','outcome']; require(min(len(t),len(c))>=30,'Require at least 30 units per arm for this approximate interval.')
    effect=float(t.mean()-c.mean()); se=math.sqrt(float(t.var()/len(t)+c.var()/len(c)))
    return {'treatment_n':len(t),'control_n':len(c),'treatment_mean':float(t.mean()),'control_mean':float(c.mean()),'absolute_difference':effect,'relative_difference':ratio(effect,float(c.mean())),'approximate_95pct_ci':[effect-1.96*se,effect+1.96*se],'randomization_confirmed':p.get('randomized') is True,'interpretation':'Causal interpretation requires verified random assignment, independent units, and no interference. Otherwise descriptive difference only.'}

