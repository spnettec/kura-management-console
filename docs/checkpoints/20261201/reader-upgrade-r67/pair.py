import importlib.util, json, hashlib, sys
from pathlib import Path
root,source=map(Path,sys.argv[1:])
spec=importlib.util.spec_from_file_location('builder',source/'kura/distrib/kura-core/prepare-key-service.py')
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
old=root/'predecessors/r65.json'
manifest=json.loads((root/'predecessors/r66.json').read_bytes())
builder.bind_published_predecessors(manifest,[old])
assert manifest['generation']['publishedPredecessorManifestSha256s']==[hashlib.sha256(old.read_bytes()).hexdigest()]
print('R65 exact original bound to R66 incoming configuration cohort')
