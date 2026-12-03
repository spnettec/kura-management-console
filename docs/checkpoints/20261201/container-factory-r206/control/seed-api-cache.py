from pathlib import Path
import hashlib
import subprocess

root = Path(__file__).resolve().parents[1]
workspace = root.parents[1]
identity = (root / 'evidence/id').read_text().strip()
docker = ['docker', '--context', 'orbstack']
assert subprocess.check_output(docker + ['inspect', '-f', '{{index .Config.Labels "org.yofc.kura.fixture"}} {{json .Mounts}}', identity], text=True).strip() == 'r206-container-factory []'
assert subprocess.check_output(['git', '-C', str(workspace / 'kura'), 'rev-parse', 'HEAD'], text=True).strip() == 'e15d27c9aec5f07c1a75a77b963f01fcca53718e'
target = root / 'cache/org/eclipse/kura/org.eclipse.kura.api/3.0.0-SNAPSHOT'
target.mkdir(parents=True, exist_ok=True)
jar = target / 'org.eclipse.kura.api-3.0.0-SNAPSHOT.jar'
if not jar.exists():
    subprocess.run(docker + ['cp', identity + ':/opt/eclipse/kura/plugins/3s/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar', str(jar)], check=True)
assert hashlib.sha256(jar.read_bytes()).hexdigest() == '848934f92cae06ba8edeb05cf3cd07599e0ecea47fb9404bb46f4d392eb58f34'
pom = subprocess.check_output(['git', '-C', str(workspace / 'kura'), 'show', 'e15d27c9aec5f07c1a75a77b963f01fcca53718e:kura/org.eclipse.kura.api/pom.xml'])
(target / 'org.eclipse.kura.api-3.0.0-SNAPSHOT.pom').write_bytes(pom)
(target / '_remote.repositories').write_text('org.eclipse.kura.api-3.0.0-SNAPSHOT.jar>=\norg.eclipse.kura.api-3.0.0-SNAPSHOT.pom>=\n')
