from pathlib import Path
import datetime,json,sys
phase,gw,digest,desired=sys.argv[1:]
record=json.load(sys.stdin)
assert record['id']==gw and record['certificateSha256']==digest and record['bindingGeneration']==1
fields=['id','certificateSha256','bindingGeneration','online','kuraAvailable','agentVersion','lastSeenAt']
out={k:record[k] for k in fields if k in record}
out['observedAt']=datetime.datetime.now(datetime.timezone.utc).isoformat()
print(json.dumps(out,sort_keys=True))
if out['online'] is not (desired!='off') or (desired!='off' and out.get('kuraAvailable') is not (desired=='on')):
    sys.exit(3)
