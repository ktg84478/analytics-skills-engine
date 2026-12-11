"""Import these functions into an ADK agent or another tool-capable runtime."""
import os
import requests

def _call(method,path,body=None):
    from google.auth.transport.requests import Request
    from google.oauth2.id_token import fetch_id_token
    url=os.environ['ANALYTICS_SERVICE_URL'].rstrip('/')
    token=fetch_id_token(Request(),url)
    response=requests.request(method,url+path,json=body,headers={'Authorization':f'Bearer {token}'},timeout=290)
    response.raise_for_status()
    return response.json()

def list_analytics_skills()->dict:
    """Discover available analytics skills, instructions, input schemas and parameters."""
    return {'skills':_call('GET','/v1/skills')}

def run_analytics(gcs_path:str,skill:str='auto',campaign_id:str|None=None,columns:dict|None=None,parameters:dict|None=None)->dict:
    """Execute registered analytics against an authorized GCS CSV or Parquet path. Use auto to run all eligible skills. Map canonical fields to source column names. Parameters are nested by skill name."""
    return _call('POST','/v1/run',{'gcs_path':gcs_path,'skill':skill,'campaign_id':campaign_id,'columns':columns or {},'parameters':parameters or {}})
