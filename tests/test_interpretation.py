import pytest
import pandas as pd
from engine.interpretation import build_context, SECTIONS
from engine.models import RunRequest
from engine.service import execute

def test_context_reconciles_and_evidence_resolves():
    d=pd.DataFrame({'hhid':['1','1','2'],'channel':['CTV','OLV','OLV'],'spend':[60,20,20]})
    req=RunRequest(gcs_path='gs://test/data/a.csv',parameters={'reach-contribution':{'include_spend':True}})
    out=execute(req,d,{})
    ctx=out['interpretation_context']
    assert ctx['sections']==SECTIONS and len(SECTIONS)==7
    assert any(x['check']=='household_union' and x['status']=='match' for x in ctx['cross_skill_checks'])
    by={x['channel']:x for x in ctx['derived_reach_efficiency']}
    assert by['CTV']['reach_efficiency_index']==pytest.approx(.25/.6)
    assert by['OLV']['reach_efficiency_index']==pytest.approx(.75/.4)
    for item in ctx['evidence_findings']:
        for ev in item['evidence']:
            value=out
            for key in ev['path'].strip('/').split('/'):
                value=value[int(key)] if isinstance(value,list) else value[key]
            assert value==ev['value']
    assert any(x['skill']=='attribution' for x in ctx['unavailable_skills'])

def test_no_success_no_actions():
    ctx=build_context({'reach':{'status':'skipped','missing_columns':['hhid']}},scoped_rows=2,campaign_id=None,columns={},parameters={})
    assert not ctx['evidence_findings'] and not ctx['conditional_actions']
    assert ctx['unavailable_skills'][0]['status']=='skipped'

def test_scope_guard_and_zero_spend():
    results={'pacing':{'status':'ok','metrics':dict(actual_spend=0,expected_spend=10,pacing_index=0,projected_spend=0,observed_days=1,elapsed_days=2)},
      'reach-contribution':{'status':'ok','metrics':dict(total_reach=1,allocated_reach=1,excluded_rows=0,total_spend=0,channels=[])}}
    ctx=build_context(results,scoped_rows=1,campaign_id='1',columns={},parameters={})
    assert not ctx['derived_reach_efficiency']
    assert any(x['status']=='scope_confirmation_required' for x in ctx['cross_skill_checks'])
    assert any('fewer' in x['text'] for x in ctx['limitations'])

def test_all_active_skills_have_storytelling():
    from engine.registry import bundled_catalog
    for skill in bundled_catalog().values():
        assert 'Analytical storytelling' in skill['instructions']
