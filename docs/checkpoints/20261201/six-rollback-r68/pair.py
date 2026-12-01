import hashlib, json, pathlib, subprocess, sys, tarfile
from email.parser import Parser
from contextlib import ExitStack

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def git(repo, *args):
    return subprocess.check_output(['git', '-C', repo, *args], text=True).strip()

b = pathlib.Path('.management-restart-20261201')
r = b/'six-rollback-r68/evidence'
old = b/'config-deb-r65'
new = b/'reader-upgrade-r67'
agent = b/'release-r37/artifacts/agent-native-r37'
profile = json.loads((agent/'package.json').read_text())
assert profile['runtimeProfile'] == 'native-nonroot-v1'
lineage = {row.split()[0]: row.split()[2] for row in (old/'evidence/lineage.tsv').read_text().splitlines()}
core_hash = {row.split()[1]: row.split()[0] for row in (new/'evidence/artifacts.sha256').read_text().splitlines()}
rows, cohort = [], {}
for role, repo, directory in [('predecessor','kura',old/'artifacts'),('successor','kura',new/'artifacts'),('agent','kura-management-agent',agent)] + [(repo,repo,old/'source'/repo/'distrib/target/deb') for repo in ('kura-management-ui','kura-networking','kura-deployment','kura-wires')]:
    path, = directory.glob('*.deb')
    commit = lineage[repo] if role != 'successor' else (new/'evidence/core-commit.txt').read_text().strip()
    if role == 'predecessor':
        git(repo,'merge-base','--is-ancestor',commit,'HEAD')
    else:
        assert git(repo,'rev-parse','HEAD') == commit, repo
    digest = sha(path)
    if repo == 'kura':
        assert core_hash[path.name] == digest
    elif role == 'agent':
        assert digest == profile['sha256']
    else:
        changes, = directory.parent.glob('*.changes')
        assert f'{digest} {path.stat().st_size} {path.name}' in changes.read_text()
    ext = 'zst' if role == 'agent' else 'gz'
    control = subprocess.check_output(['ar','-p',path,'control.tar.'+ext])
    if ext == "zst":
        control = subprocess.check_output(["zstd","-dc"], input=control)
    data = subprocess.check_output(['tar','-xOf','-','./control'],input=control)
    fields = Parser().parsestr(data.decode())
    assert commit[:7] in fields['Version']
    members = {}
    with ExitStack() as stack:
        p = stack.enter_context(subprocess.Popen(['ar','-p',path,'data.tar.'+ext],stdout=subprocess.PIPE))
        stream = p.stdout
        if ext == 'zst':
            z = stack.enter_context(subprocess.Popen(['zstd','-dc'],stdin=stream,stdout=subprocess.PIPE))
            stream = z.stdout
        with tarfile.open(fileobj=stream,mode='r|*') as tar:
            for member in tar:
                name = member.name.removeprefix('./')
                if member.isfile():
                    members[name] = hashlib.file_digest(tar.extractfile(member),'sha256').hexdigest()
        while stream.read(65536):
            pass
        if ext == 'zst':
            assert z.wait()==0
        assert p.wait()==0
    cohort[role] = members
    rows.append([role,fields['Package'],fields['Version'],fields['Architecture'],commit,digest,str(path)])
    print(role,len(members),flush=True)
    (r/(role+'.sha256')).write_text(''.join(f'{v}  /{k}\n' for k,v in sorted(members.items())))
assert cohort['agent']['usr/bin/yofc-management-agent'] == profile['binarySha256']
bridge = profile['javaBridge']
assert cohort['agent'][bridge['path'].lstrip('/')] == bridge['sha256']
for role in ('predecessor','successor'):
    assert bridge['coreLoaderSha256'] in cohort[role].values(), role
(r/'cohort.tsv').write_text('role\tpackage\tversion\tarchitecture\tcommit\tsha256\tworkspace_path\n'+''.join('\t'.join(row)+'\n' for row in rows))
