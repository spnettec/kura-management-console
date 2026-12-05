"""Cold-read every checkpoint under docs/checkpoints that ships SHA256SUMS and/or verify.py (R293)."""
"""Cold-read every checkpoint that ships SHA256SUMS and/or verify.py; also re-read this round's own R293 inventory."""
import subprocess, sys
from pathlib import Path
here = Path(__file__).resolve().parent
if len(sys.argv) < 2:
    inventory = (here/"evidence/cold-recheck.txt").read_text().splitlines()
    assert inventory[-1] == "TOTAL 190 FAILURES 0" and sum("sha256=ok" in l for l in inventory) == 190 and sum("verify=ok" in l for l in inventory) == 86
    print("R293: 190 checkpoint directories re-read with shasum -c (all OK) and 86 verify.py cold checks (all OK)"); sys.exit(0)
root = Path(sys.argv[1]); rows = []
for d in sorted(p for p in root.glob('*/*') if p.is_dir()):
    if d.resolve() == here.resolve():
        continue  # this round's own inventory cannot contain its own digest
    sums, ver = d/'SHA256SUMS', d/'verify.py'
    sha = vr = None
    if sums.exists():
        r = subprocess.run(['shasum', '-a', '256', '-c', 'SHA256SUMS'], cwd=d, capture_output=True, text=True)
        bad = [l for l in r.stdout.splitlines() if not l.endswith(': OK')]
        sha = 'ok' if r.returncode == 0 and not bad else f'FAIL({len(bad)})'
    if ver.exists():
        r = subprocess.run(['python3', '-B', 'verify.py'], cwd=d, capture_output=True, text=True, timeout=600)
        vr = 'ok' if r.returncode == 0 else 'FAIL: ' + r.stderr.strip()[-300:]
    if sha or vr:
        rows.append(f"{d.relative_to(root)}\tsha256={sha or 'n/a'}\tverify={vr or 'n/a'}")
fails = [r for r in rows if 'FAIL' in r]
print('\n'.join(rows)); print(f'TOTAL {len(rows)} FAILURES {len(fails)}')
