import json
from engine.registry import bundled_catalog
print(json.dumps(bundled_catalog(),indent=2))
