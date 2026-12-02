import hashlib, sys, unittest
from pathlib import Path
home=(Path('/opt/eclipse/kura')/'bin').resolve(strict=True)
sys.path[:0]=[str(home), '/srv/yofc-r140']
import test_nm_handback as test
import kura_nm_handback, kura_recovery_launch, kura_snapshot_publication, kura_key_service
for mod in (kura_nm_handback, kura_recovery_launch, kura_snapshot_publication, kura_key_service):
    p=Path(mod.__file__).resolve(strict=True)
    assert p.parent==home
    print('Installed',p.name,hashlib.sha256(p.read_bytes()).hexdigest(),flush=True)
suite=unittest.defaultTestLoader.loadTestsFromModule(test)
result=unittest.TextTestRunner(verbosity=2).run(suite)
assert result.testsRun==8 and not result.skipped and result.wasSuccessful()
