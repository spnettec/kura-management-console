"""Apply the R141 release expectations to reviewed package differences."""
import json
from pathlib import Path
import sys

def verify(path, changed_script):
    data = json.loads(path.read_bytes())
    if data['members'] != [730,730] or data['jars'] != [233,233]:
        raise ValueError(f'{path.name}: member counts changed')
    if any(a is None or b is None or a[:-1] != b[:-1] for a,b in data['memberDifferences'].values()):
        raise ValueError(f'{path.name}: path set or member metadata changed')
    entries = data['changedArchiveEntries']
    if len(entries) != 45 or set(entries) != set(data['manifestChanges']):
        raise ValueError(f'{path.name}: unexpected changed JAR set')
    for name, differences in entries.items():
        fields = data['manifestChanges'][name]
        if set(differences) != {'META-INF/MANIFEST.MF'} or set(fields) != {'0/Bundle-Version'}:
            raise ValueError(f'{name}: unexpected JAR content change')
        old, new = fields['0/Bundle-Version']
        before = old[0].rsplit('.',1)
        after = new[0].rsplit('.',1)
        if len(old)!=1 or len(new)!=1 or before[0]!=after[0] or not all(v[1].isdecimal() for v in (before,after)) or int(before[1])>=int(after[1]):
            raise ValueError(f'{name}: invalid bundle version transition {old} -> {new}')
    home = 'data/opt/eclipse/kura_6.0.0-SNAPSHOT_linux/'
    allowed = {'control/'+name for name in ['control','postinst','preinst','md5sums']}
    allowed.update(home+name for name in ['bin/'+changed_script,'libexec/clock-broker/cohort.json','libexec/key-backup/manifest.json'])
    if set(data['memberDifferences']) - set(entries) != allowed:
        raise ValueError(f'{path.name}: unexpected non-JAR differences')
    print(f'{path.name}: all archive checks passed')

if __name__=='__main__':
    root=Path(sys.argv[1])
    verify(root/'kura-core-to-kura-core-successor.json','kura_key_service_lifecycle.py')
    verify(root/'kura-core-successor-to-kura-core-handback.json','kura_nm_handback.py')
