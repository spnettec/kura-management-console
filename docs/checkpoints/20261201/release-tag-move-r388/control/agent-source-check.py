#!/usr/bin/env python3
# R388: proves that the R335 package was built from the commit the agent tag now points at: every source file of the
# package's source manifest is compared with the same path in commit 23508ca of kura-management-agent.
import hashlib, json, subprocess, sys
workspace, manifest_path, out = sys.argv[1:4]
m = json.load(open(manifest_path))
rev = '23508cac83e678c2b5d32f1b9d6f611d82814b7b'
lines = ['# source manifest of the R335 agent package against commit %s of kura-management-agent' % rev, '']
lines.append('manifest sha256 (as recorded by the package.json of R335): see sourceManifestSha256')
files = m['sourceFiles']
tracked = set(subprocess.run(['git', '-C', workspace + '/kura-management-agent', 'ls-tree', '-r', '--name-only', rev], capture_output=True, text=True, check=True).stdout.split('\n')) - {''}
mismatch, missing, same = [], [], []
for f in files:
    p = f['path']
    r = subprocess.run(['git', '-C', workspace + '/kura-management-agent', 'show', '%s:%s' % (rev, p)], capture_output=True)
    if r.returncode != 0:
        missing.append(p); continue
    if hashlib.sha256(r.stdout).hexdigest() == f['sha256']:
        same.append(p)
    else:
        mismatch.append(p)
src_paths = {f['path'] for f in files}
unlisted = sorted(p for p in tracked if p.startswith(('src/', 'crates/', 'packaging/')) or p in ('Cargo.toml', 'Cargo.lock', 'rust-toolchain.toml'))
unlisted = [p for p in unlisted if p not in src_paths]
lines.append('files in the manifest: %d' % len(files))
lines.append('byte-identical with the commit: %d' % len(same))
lines.append('differing: %d %s' % (len(mismatch), mismatch))
lines.append('not in the commit: %d %s' % (len(missing), missing))
lines.append('tracked source files of the commit not in the manifest: %d %s' % (len(unlisted), unlisted))
assert not mismatch and missing == ['Cargo.toml.staged'] and not unlisted
open(out, 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
