import os
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
import pandas as pd

class SourceError(ValueError): pass

def parse_uri(uri):
    u = urlsplit(uri)
    if u.scheme != 'gs' or not u.netloc or not u.path.strip('/') or u.query or u.fragment or '@' in u.netloc or ':' in u.netloc or '%' in uri or '\\' in uri or any(p in ('.','..') for p in u.path.split('/')):
        raise SourceError('Use gs://bucket/object or gs://bucket/prefix/ (no globs).')
    bucket, key = u.netloc, u.path[1:]
    allowed = [x.strip() for x in os.getenv('ALLOWED_GCS_PREFIXES','').split(',') if x.strip()]
    if not any(uri.startswith(a) for a in allowed if a.startswith('gs://') and a.endswith('/')):
        raise SourceError('GCS path is outside configured allowed prefixes.')
    return bucket, key

def load_gcs(uri, client=None):
    bucket, key = parse_uri(uri)
    if client is None:
        from google.cloud import storage
        client = storage.Client()
    max_files = int(os.getenv('MAX_FILES','100'))
    max_bytes = int(os.getenv('MAX_BYTES','134217728'))
    max_rows = int(os.getenv('MAX_ROWS','1000000'))
    if key.endswith('/'):
        blobs = []
        scanned = 0
        for blob in client.list_blobs(bucket, prefix=key, timeout=30):
            scanned += 1
            if scanned > max_files * 20: raise SourceError('Too many objects under prefix.')
            if blob.name.lower().endswith(('.csv','.parquet')):
                blobs.append(blob)
                if len(blobs) > max_files: raise SourceError('Too many data files; narrow the prefix.')
    else:
        if not key.lower().endswith(('.csv','.parquet')): raise SourceError('Only CSV and Parquet are supported.')
        blob = client.bucket(bucket).blob(key); blob.reload(timeout=30); blobs = [blob]
    if not blobs: raise SourceError('No supported data files found.')
    if any(b.size is None or b.generation is None for b in blobs): raise SourceError('Missing object metadata.')
    if sum(b.size for b in blobs) > max_bytes: raise SourceError('Input exceeds byte limit; narrow the prefix.')
    suffixes = {Path(b.name).suffix.lower() for b in blobs}
    if len(suffixes) != 1: raise SourceError('Mixed CSV and Parquet prefixes are not supported.')
    frames, rows, schema = [], 0, None
    with TemporaryDirectory() as tmp:
        for i, b in enumerate(sorted(blobs,key=lambda x:x.name)):
            path = Path(tmp) / f'{i}{Path(b.name).suffix.lower()}'
            b.download_to_filename(str(path), if_generation_match=int(b.generation), timeout=60)
            if path.suffix == '.csv':
                frame = pd.read_csv(path, dtype='string', keep_default_na=False, na_values=[''], nrows=max_rows-rows+1)
            else:
                import duckdb
                with duckdb.connect(config={'memory_limit':'512MB','threads':'2','enable_external_access':'true'}) as con:
                    frame = con.execute('SELECT * FROM read_parquet(?) LIMIT ?', [str(path),max_rows-rows+1]).df()
            rows += len(frame)
            if rows > max_rows: raise SourceError('Input exceeds row limit; narrow the prefix.')
            if schema is None: schema = set(frame.columns)
            if set(frame.columns) != schema: raise SourceError('Files must have matching columns.')
            frames.append(frame)
    return pd.concat(frames, ignore_index=True), {'files':len(blobs),'rows':rows,'bytes':sum(b.size for b in blobs), 'objects':[{'name':b.name,'generation':str(b.generation)} for b in sorted(blobs,key=lambda x:x.name)]}
