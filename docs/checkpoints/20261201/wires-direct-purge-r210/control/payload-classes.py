"""Compare the running class locations to the actual installed package members."""
from pathlib import Path
from zipfile import ZipFile
import hashlib

base = Path('/opt/eclipse/kura')
engine = base / 'plugins/4s/org.eclipse.kura.script.provider-1.0.0-SNAPSHOT.jar'
consumer = base / 'siblings/wires/4s/org.eclipse.kura.wire.script.tools-3.0.0-SNAPSHOT.jar'
names = {
    engine: ['org/eclipse/kura/script/wire/WireScriptEngine.class'],
    consumer: [
        'org/eclipse/kura/wire/script/tools/filter/component/FilterComponent.class',
        'org/eclipse/kura/wire/script/tools/conditional/component/ConditionalComponent.class',
    ],
}
receipt = (base/'data/r210-observer/restored.receipt').read_text()
for jar, classes in names.items():
    with jar.open('rb') as stream:
        print('JAR', hashlib.file_digest(stream, 'sha256').hexdigest(), jar)
    with ZipFile(jar) as archive:
        for name in classes:
            digest = hashlib.sha256(archive.read(name)).hexdigest()
            assert name.removesuffix('.class').replace('/', '.') + ' sha256=' + digest in receipt
            print('CLASS', digest, name)
assert not list((base/'siblings/wires').rglob('*script.provider*.jar'))
