import pandas as pd
import pytest
from fastapi.testclient import TestClient
from engine.analytics import reach,pacing,attribution,forecast,incrementality,anomaly,SkillError
from engine.models import RunRequest
from engine.service import execute,app
from engine.source import parse_uri,load_gcs,SourceError

def test_reach():
    d=pd.DataFrame({'hhid':['1','2','2','3','3'],'channel':['CTV','CTV','OLV','OLV','OLV']})
    r=reach(d,{'baseline_channel':'CTV','comparison_channel':'OLV'})
    assert r['total_reach']==3 and r['comparisons'][0]['incremental_reach']==1
    assert r['comparisons'][0]['jaccard']==pytest.approx(1/3)

def test_pacing():
    d=pd.DataFrame({'date':['2026-01-01','2026-01-02'],'spend':[50,50]})
    r=pacing(d,{'budget':1000,'start_date':'2026-01-01','end_date':'2026-01-10','as_of_date':'2026-01-02'})
    assert r['pacing_index']==.5 and r['projected_spend']==500

def test_attribution():
    d=pd.DataFrame({'conversion_id':['1','1','2'],'channel':['CTV','OLV','CTV'],'touch_timestamp':['2026-01-01','2026-01-02','2026-02-01'],'conversion_timestamp':['2026-01-03','2026-01-03','2026-01-03']})
    r=attribution(d,{}); assert r['attributed_conversions']==1 and r['unattributed_conversions']==1
    assert sum(x['credit'] for x in r['channel_credit'])==1
    r=attribution(d,{'model':'last_touch'}); assert r['channel_credit']==[{'channel':'OLV','credit':1.0}]

def test_forecast():
    d=pd.DataFrame({'date':pd.date_range('2026-01-01',periods=35),'value':[i%7 for i in range(35)]})
    r=forecast(d,{'horizon_days':7}); assert r['model']=='seasonal_naive_7' and [x['value'] for x in r['forecast']]==list(range(7))
    with pytest.raises(SkillError): forecast(d.drop(index=3),{})

def test_incrementality():
    d=pd.DataFrame({'unit_id':range(60),'group':['treatment']*30+['control']*30,'outcome':[2]*30+[1]*30})
    r=incrementality(d,{}); assert r['absolute_difference']==1 and not r['randomization_confirmed']
    with pytest.raises(SkillError): incrementality(pd.concat([d,d]),{})

def test_anomaly():
    d=pd.DataFrame({'date':pd.date_range('2026-01-01',periods=30),'value':[10]*29+[100]})
    r=anomaly(d,{}); assert r['flag_count']==1 and r['flags'][0]['reason']=='zero_mad_change'

def test_auto_and_mapping():
    d=pd.DataFrame({'cid':['1','1','2'],'house':['001','002','003'],'media':['CTV','OLV','OLV']})
    r=execute(RunRequest(gcs_path='gs://test/data/a.csv',campaign_id='1',columns={'campaign_id':'cid','hhid':'house','channel':'media'}),d,{})
    assert r['scoped_rows']==2 and r['results']['reach']['status']=='ok' and r['results']['pacing']['status']=='skipped'

def test_allowlist(monkeypatch):
    monkeypatch.setenv('ALLOWED_GCS_PREFIXES','gs://test/data/')
    assert parse_uri('gs://test/data/a.csv')==('test','data/a.csv')
    for path in ['gs://test/data2/a.csv','https://test/data/a.csv','gs://test/data/../secret/a.csv','gs://other/data/a.csv']:
        with pytest.raises(SourceError): parse_uri(path)

def test_mock_gcs_and_http(monkeypatch):
    monkeypatch.setenv('ALLOWED_GCS_PREFIXES','gs://test/data/')
    class Blob:
        name='data/a.csv'; size=30; generation=1
        def download_to_filename(self,path,**kwargs):
            assert kwargs['if_generation_match']==1
            from pathlib import Path
            Path(path).write_text('hhid,channel\n001,CTV\n002,OLV\n')
    class Client:
        def list_blobs(self,*args,**kwargs): return [Blob()]
    df,meta=load_gcs('gs://test/data/',Client()); assert df.hhid.iloc[0]=='001' and meta['rows']==2
    monkeypatch.setattr('engine.service.load_gcs',lambda _: (df,meta))
    client=TestClient(app); assert len(client.get('/v1/skills').json())==6
    assert client.post('/v1/run',json={'gcs_path':'gs://test/data/'}).json()['results']['reach']['status']=='ok'

def test_registry_contracts():
    import copy
    from engine.registry import bundled_catalog, validate_registry
    b=bundled_catalog(); remote=copy.deepcopy(b); remote['reach']['instructions']+='\nUpdated interpretation.'
    assert validate_registry(remote,b)['reach']['instructions'].endswith('Updated interpretation.')
    remote['reach']['handler']='arbitrary'
    with pytest.raises(ValueError): validate_registry(remote,b)

def test_missing_parameters():
    d=pd.DataFrame({'date':['2026-01-01'],'spend':[20]})
    r=execute(RunRequest(gcs_path='gs://test/data/a.csv',skill='pacing'),d,{})
    assert r['results']['pacing']['status']=='invalid_input'
