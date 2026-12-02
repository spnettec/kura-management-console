from pathlib import Path
import hashlib,json,subprocess,shutil
root=Path(__file__).resolve().parent.parent
previous=root.parent/"wires-core-script-r150"
paths=[root/"build/cache",previous/"build/cache",root/"build/kura/kura/distrib/target",root/"build/kura/kura/distrib/kura-core/target"]
def run(*args):
    return subprocess.check_output(args,text=True)
def free():
    return int(run("df","-k",root).splitlines()[-1].split()[3])
assert (root/"evidence/park.exit").read_text().strip()=="0"
for name in ("core","deb","wires","installed","core-only","reinstalled","payload"):
    assert (root/f"evidence/{name}.exit").read_text().strip()=="0"
debs=list((root/"artifacts").glob("*.deb"))
assert len(debs)==2
for f in debs:
    actual=hashlib.file_digest(f.open("rb"),"sha256").hexdigest()
    assert actual in (root/"evidence/payload.log").read_text()
ids=run("docker","--context","orbstack","ps","-aq").split()
mounts=[Path(m["Source"]).resolve() for c in json.loads(run("docker","--context","orbstack","inspect",*ids)) for m in c["Mounts"] if m.get("Source")]
state=subprocess.run(["lsof","-nP","-F","n"],capture_output=True,text=True)
assert state.returncode==0
opened=[Path(l[1:]) for l in state.stdout.splitlines() if l.startswith("n/")]
for p in paths:
    assert p.resolve()==p and p.is_dir()
    assert not any(p==x or p in x.parents for x in opened)
    assert not any(p==x or p in x.parents or x in p.parents for x in mounts)
before=free()
total=0
for p in paths:
    kb=int(run("du","-sk",p).split()[0])
    total+=kb
    shutil.rmtree(p)
    print(p.relative_to(root.parent),kb,sep="\t")
after=free()
print("removed_directory_KiB",total,"host_before_KiB",before,"host_after_KiB",after,"host_delta_KiB",after-before,sep="\t")
