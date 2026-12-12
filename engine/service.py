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

def _scope_rows(req: RunRequest, df: pd.DataFrame, registry: dict) -> pd.DataFrame:
    valid_columns = {'campaign_id'}
    for metadata in registry.values():
        valid_columns.update(metadata['required_columns'])
    if set(req.columns) - valid_columns:
        raise HTTPException(422, 'Unknown canonical column mapping')

    # One source field can populate multiple canonical columns.
    canonical = pd.DataFrame(index=df.index)
    for column in valid_columns:
        source = req.columns.get(column, column)
        if source in df.columns:
            canonical[column] = df[source]
    if req.campaign_id is not None:
        if 'campaign_id' not in canonical:
            raise HTTPException(422, 'Campaign filter requires campaign_id column')
        canonical = canonical[canonical.campaign_id.astype('string') == str(req.campaign_id)]
    if canonical.empty:
        raise HTTPException(422, 'No input rows match the requested scope')
    return canonical


def _execute_skill(name: str, metadata: dict, df: pd.DataFrame, supplied: dict) -> dict:
    missing = sorted(set(metadata['required_columns']) - set(df.columns))
    if missing:
        return {'status': 'skipped', 'missing_columns': missing}

    defaults = metadata['parameters']
    if name == 'reach':
        defaults = {'baseline_channel': None, 'comparison_channel': None}
    unknown = set(supplied) - set(defaults)
    if unknown:
        return {'status': 'invalid_input', 'reason': f'Unknown parameters: {sorted(unknown)}'}

    try:
        metrics = HANDLERS[name](df, {**defaults, **supplied})
        json.dumps(metrics, allow_nan=False)
    except (SkillError, ValueError, TypeError, OverflowError) as exc:
        return {'status': 'invalid_input', 'reason': str(exc)[:300]}
    return {'status': 'ok', 'version': metadata['version'], 'metrics': metrics}


def execute(req: RunRequest, df: pd.DataFrame, provenance: dict) -> dict:
    registry = catalog()
    if req.skill != 'auto' and req.skill not in registry:
        raise HTTPException(422, 'Unknown skill')
    if set(req.parameters) - set(registry):
        raise HTTPException(422, 'Unknown skill in parameters')

    canonical = _scope_rows(req, df, registry)
    scoped_rows = len(canonical)
    names = registry if req.skill == 'auto' else [req.skill]
    results = {
        name: ({'status': 'skipped', 'reason': 'Geo experiments require explicit skill selection.'}
               if req.skill == 'auto' and name == 'geo-incrementality' else
               _execute_skill(name, registry[name], canonical, req.parameters.get(name, {})))
        for name in names
    }
    return {
        'gcs_path': req.gcs_path,
        'campaign_id': req.campaign_id,
        'source': provenance,
        'scoped_rows': scoped_rows,
        'results': results,
        'interpretation_context': build_context(
            results, scoped_rows=scoped_rows, campaign_id=req.campaign_id,
            columns=req.columns, parameters=req.parameters,
        ),
    }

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
