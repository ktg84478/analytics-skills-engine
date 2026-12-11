from fastapi import FastAPI, HTTPException
from .models import RunRequest
from .source import load_gcs, SourceError
from .analytics import HANDLERS, SkillError
from .registry import catalog
from .interpretation import build_context
import logging, json
import pandas as pd

app=FastAPI(title='Analytics Skill Engine', version='1.0.0',description='Private, allowlisted GCS analytics. No arbitrary SQL or uploaded executable code.')
log=logging.getLogger(__name__)

@app.get('/healthz')
def health(): return {'status':'ok'}

@app.get('/v1/skills')
def skills(): return list(catalog().values())

@app.get('/v1/skills/{name}')
def skill(name:str):
    item=catalog().get(name)
    if item is None: raise HTTPException(404,'Unknown skill')
    return item

def execute(req, df, provenance):
    registry=catalog()
    if req.skill!='auto' and req.skill not in registry: raise HTTPException(422,'Unknown skill')
    if set(req.parameters)-set(registry): raise HTTPException(422,'Unknown skill in parameters')
    valid_columns=set().union(*(set(x['required_columns']) for x in registry.values()),{'campaign_id'})
    if set(req.columns)-valid_columns: raise HTTPException(422,'Unknown canonical column mapping')
    # Mapping convention: canonical field -> input field. Construct explicitly, allowing one source field for multiple metrics.
    canonical=pd.DataFrame(index=df.index)
    for k in valid_columns:
        source=req.columns.get(k,k)
        if source in df.columns: canonical[k]=df[source]
    if req.campaign_id is not None:
        if 'campaign_id' not in canonical: raise HTTPException(422,'Campaign filter requires campaign_id column')
        canonical=canonical[canonical.campaign_id.astype('string')==str(req.campaign_id)]
    if canonical.empty: raise HTTPException(422,'No input rows match the requested scope')
    results={}
    for name in registry if req.skill=='auto' else [req.skill]:
        meta=registry[name]; missing=sorted(set(meta['required_columns'])-set(canonical.columns))
        if missing:
            results[name]={'status':'skipped','missing_columns':missing}; continue
        supplied=req.parameters.get(name,{})
        defaults=meta['parameters']
        if name=='reach': defaults={'baseline_channel':None,'comparison_channel':None}
        unknown=set(supplied)-set(defaults)
        if unknown:
            results[name]={'status':'invalid_input','reason':f'Unknown parameters: {sorted(unknown)}'}; continue
        try:
            params={**defaults,**supplied}
            metrics=HANDLERS[name](canonical,params)
            json.dumps(metrics,allow_nan=False)
            results[name]={'status':'ok','version':meta['version'],'metrics':metrics}
        except (SkillError,ValueError,TypeError,OverflowError) as e:
            results[name]={'status':'invalid_input','reason':str(e)[:300]}
    return {'gcs_path':req.gcs_path,'campaign_id':req.campaign_id,'source':provenance,'scoped_rows':len(canonical),'results':results, 'interpretation_context':build_context(results,scoped_rows=len(canonical),campaign_id=req.campaign_id,columns=req.columns,parameters=req.parameters)}

@app.post('/v1/run',operation_id='run_analytics')
def run(req:RunRequest):
    if req.skill!='auto' and req.skill not in HANDLERS: raise HTTPException(422,'Unknown skill')
    try:
        df, provenance=load_gcs(req.gcs_path)
    except SourceError as e: raise HTTPException(422,str(e)) from e
    except Exception as e:
        log.warning('Source load failed: %s',type(e).__name__)
        raise HTTPException(502,'Could not read source; verify IAM, object format and availability.') from e
    return execute(req,df,provenance)
