from pathlib import Path
import json, os, time, threading
from urllib.parse import urlsplit
import yaml
from .analytics import HANDLERS
ROOT=Path(__file__).resolve().parents[1]/'skills'
_lock=threading.Lock()
_cache={}

def bundled_catalog():
    items={}
    for name in HANDLERS:
        p=ROOT/name
        meta=yaml.safe_load((p/'skill.yaml').read_text())
        if meta['handler']!=name or meta['name']!=name: raise RuntimeError('Invalid bundled registry')
        items[name]={**meta,'instructions':(p/'SKILL.md').read_text()}
    return items

def validate_registry(remote, baseline):
    if not isinstance(remote,dict) or set(remote)!=set(baseline): raise ValueError('Registry must contain the bundled skill names.')
    for name,entry in remote.items():
        b=baseline[name]
        if not isinstance(entry,dict) or set(entry)!=set(b) or any(entry[k]!=b[k] for k in ['name','handler','required_columns','parameters']):
            raise ValueError('Remote registry cannot modify executable contracts.')
        if not isinstance(entry['version'],str) or not 1<=len(entry['version'])<=64 or not isinstance(entry['instructions'],str) or not 1<=len(entry['instructions'])<=16000:
            raise ValueError('Invalid remote skill version or instructions.')
    return remote

def remote_catalog(uri,baseline,client=None):
    u=urlsplit(uri)
    if u.scheme!='gs' or not u.netloc or not u.path.endswith('.json') or u.query or u.fragment: raise ValueError('SKILL_REGISTRY_URI must reference a GCS JSON object.')
    if client is None:
        from google.cloud import storage
        client=storage.Client()
    blob=client.bucket(u.netloc).blob(u.path[1:]); blob.reload(timeout=15)
    if blob.size is None or blob.size>262144 or blob.generation is None: raise ValueError('Invalid registry size or generation.')
    raw=blob.download_as_bytes(if_generation_match=int(blob.generation),timeout=15)
    return validate_registry(json.loads(raw),baseline)

def catalog():
    baseline=bundled_catalog(); uri=os.getenv('SKILL_REGISTRY_URI')
    if not uri: return baseline
    with _lock:
        now=time.monotonic()
        if _cache.get('uri')==uri and now-_cache['loaded']<300: return _cache['items']
        items=remote_catalog(uri,baseline)
        _cache.update(uri=uri,loaded=now,items=items)
        return items
