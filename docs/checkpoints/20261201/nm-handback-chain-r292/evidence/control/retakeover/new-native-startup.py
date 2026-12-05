import hashlib
import json
import subprocess
from pathlib import Path
from time import monotonic,sleep

source = Path("commissioning-probe.py").read_text().split("from time import sleep")[0]
exec(compile(source, "commissioning socket", "exec"))

root = Path("/var/lib/kura-management-nm-writer")
operation = Path("operation.id").read_text().strip()
parent = json.loads(Path("prepare.raw").read_text())["result"]
finished = json.loads(Path("initializationOriginal.raw").read_text())["result"]
assert parent["operationId"] == operation and finished["operationId"] == operation
assert finished["state"] == "FENCED" and finished["initialization"]["state"] == "COMMITTED"
assert finished["nativeTransfer"]["state"] == "APPLIED"
token = parent["confirmationToken"]
command = ["/usr/sbin/runuser","--user","root","--group","kura-management","--",
           "/usr/bin/yofc-management-agent","native-nm-startup",operation]

def property_of(unit, name):
    return subprocess.check_output(["/usr/bin/systemctl","show","-P",name,unit], text=True).strip()

def phase(name, expected=None, child=None, path=None):
    approval={"confirmationToken":token}
    if child is not None:
        approval["startupConfirmationToken"]=child
    proc=subprocess.run([*command,name,*([str(path)] if path else [])],input=json.dumps(approval),
                        text=True,capture_output=True,timeout=150,check=False)
    Path(f"startup-{name}.raw").write_text(proc.stdout+proc.stderr)
    if proc.returncode:
        print("Startup",name,"exit",proc.returncode,proc.stderr[:700],flush=True)
        raise SystemExit(10)
    result=json.loads(proc.stdout)
    print("Startup",name,{k:result[k] for k in ("state","profileId","operationId","planSha256",
        "requiredReservedPids","associationReceiptSha256","unitStarted","unitActionsIssued",
        "startupFilesChanged","stop","start","publication","completion") if k in result},flush=True)
    if expected is not None:
        assert result["state"]==expected, (name,result.get("state"))
    return result

expected_source=Path("source-profile.id").read_text().strip()
parent_before=phase("original","FENCED")
assert "startup" not in parent_before
old=int(property_of("kura.service","MainPID"))
agent=property_of("kura-management-agent-v2.service","MainPID")
nm=property_of("NetworkManager.service","MainPID")
assert old>1 and int(agent)>1 and int(nm)>1
jvm=Path("/etc/kura-startup/nm-owner.jvm.args")
stem=Path("/opt/eclipse/kura/bin")
launcher=stem/"start_kura_background.sh"
unit=Path("/usr/lib/systemd/system/kura.service")
files=[unit,jvm,launcher,stem/"kura_key_store.py",stem/"kura_credential_env.sh",stem/"gen_config_ini.sh"]
files += [Path(item) for item in property_of("kura.service","DropInPaths").split()]
assert len(files)==len(set(files)) and property_of("kura.service","FragmentPath")==str(unit)
request=Path("/srv/yofc-r292/r234/startup-request.json")
request.write_text(json.dumps({"schema":1,"profileId":expected_source,"unit":"kura.service",
    "unitFile":str(unit),"jvmArgsPath":str(jvm),"timeoutSeconds":90,"validForSeconds":600,
    "componentPids":["org.eclipse.kura.net.admin.NetworkConfigurationService"],
    "checkIds":["kura.network.status-observation"],
    "launcherKind":"packaged-background","launcherScriptPath":str(launcher),
    "profileFiles":[{"path":str(item),"sha256":hashlib.sha256(item.read_bytes()).hexdigest()} for item in files]}))
old_args=jvm.read_bytes()
sealed=phase("seal",path=request)
assert sealed["profileId"]==expected_source and not sealed["unitStarted"]
prepared=phase("prepare","PREPARED")
assert len(prepared["requiredReservedPids"])==3 and not prepared["unitActionsIssued"]
assert int(property_of("kura.service","MainPID"))==old
assert jvm.read_bytes()==old_args
child=prepared["confirmationToken"]
verified=phase("verify","OLD_JVM_ASSOCIATED",child=child)
assert verified["profileId"]==prepared["profileId"] and not verified["unitActionsIssued"]
assert int(property_of("kura.service","MainPID"))==old and jvm.read_bytes()==old_args
phase("stop","STOPPED",child=child)
assert property_of("kura.service","MainPID")=="0"
assert property_of("kura-management-agent-v2.service","MainPID")==agent
assert jvm.read_bytes()==old_args
lan_units = ("kura-dhcp.service", "named.service", "NetworkManager.service")
lan_before = {unit: property_of(unit, "MainPID") for unit in lan_units}
assert all(int(pid)>1 for pid in lan_before.values()), lan_before
print("Original listener PIDs while Core Main is stopped", lan_before, flush=True)
phase("publish","FILES_PUBLISHED",child=child)
assert property_of("kura.service","MainPID")=="0"
generated=jvm.read_text()
assert hashlib.sha256(jvm.read_bytes()).hexdigest()==prepared["generatedArgumentsSha256"]
assert "-Dkura.network.confirmed.provider=nm-agent-v1" in generated
assert "-Dkura.firewall.provider=agent" in generated
phase("start","STARTED",child=child)
new=int(property_of("kura.service","MainPID"))
assert new>1 and new!=old
assert property_of("kura-management-agent-v2.service","MainPID")==agent
assert property_of("NetworkManager.service","MainPID")==nm
for attempt in range(24):
    actual=call("network.nm.writer.startup.observe",{"mainPid":new,"query":{"kind":"owner"}})
    if "result" in actual:
        break
    sleep(2)
assert "result" in actual,actual
Path("startup-current-owner.raw").write_text(json.dumps(actual)+"\n")
print("New Kura Main exposes actual ownership",old,"->",new,flush=True)
assert Path(f"/proc/{new}/fd/9").readlink()==Path("/run/kura-key-service/writers/lease.lock")
phase("complete","STARTUP_VERIFIED",child=child)
active=phase("activate","COMMITTED")
assert active["operationId"]==operation
review=call("network.nm.writer.review",{"handoverOperationId":operation})
assert review.get("result",{}).get("ownership")=="CURRENT_CORE_VERIFIED",review
print("Committed ownership and actual broker binding checked",flush=True)
assert {unit: property_of(unit, "MainPID") for unit in lan_units} == lan_before
