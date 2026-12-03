from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess

root = Path(__file__).resolve().parents[1]
targets = [root / 'private/classpath', root / 'private/classes']
assert root.name == 'filesystem-factory-r205'
before = int(subprocess.check_output(['du', '-sk', str(root)], text=True).split()[0])
free_before = shutil.disk_usage(root).free
rows = []
for target in targets:
    assert target.is_dir() and not target.is_symlink()
    check = subprocess.run(['lsof', '-nP', '+D', str(target)], capture_output=True, text=True)
    assert check.returncode == 1 and not check.stdout and not check.stderr, check
    for path in sorted(target.rglob('*')):
        if not path.is_file():
            continue
        assert not path.is_symlink()
        digest = hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()
        if target.name == 'classpath':
            assert re.search(r'^' + digest + r'  .*private/classpath/' + re.escape(path.name) + r'$',
                             (root / 'evidence/probe-build.log').read_text(), re.M)
        rows.append(dict(path=str(path.relative_to(root)), bytes=path.stat().st_size, sha256=digest,
                         retained='installed formal JARs and source/probe.jar', open_consumers=0))
    shutil.rmtree(target)
after = int(subprocess.check_output(['du', '-sk', str(root)], text=True).split()[0])
free_after = shutil.disk_usage(root).free
print(json.dumps(dict(deleted=rows, directory_before_kib=before, directory_after_kib=after,
                      directory_reduction_kib=before-after, host_free_before_bytes=free_before,
                      host_free_after_bytes=free_after, host_free_delta_bytes=free_after-free_before), indent=2))
