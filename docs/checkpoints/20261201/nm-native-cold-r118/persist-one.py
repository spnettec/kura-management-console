from pathlib import Path
source=Path('delegated-live.py').read_text().split('assert PRIMARY != SECONDARY and ROOT.is_dir()')[0]
exec(compile(source,'typed writer helpers','exec'))
assert PRIMARY != SECONDARY and ROOT.is_dir()
review=local("network.nm.writer.review",{"handoverOperationId":HANDOVER})
assert review.get("result",{}).get("ownership")=="CURRENT_CORE_VERIFIED"
profile_uuid=output("nmcli","-g","connection.uuid","connection","show",PROFILE)
verify("192.0.2.10",0)
trial("cold-persist","192.0.2.13","confirm","COMMITTED","192.0.2.13")
