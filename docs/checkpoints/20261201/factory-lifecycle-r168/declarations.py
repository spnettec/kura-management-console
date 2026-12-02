from collections import defaultdict
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET


def tag(node):
    return node.tag.rsplit('}', 1)[-1]


def scan(repo):
    names = subprocess.check_output(['git', '-C', str(repo), 'ls-files', '-z', '*OSGI-INF/*.xml']).decode().split('\0')
    modules = defaultdict(dict)
    for name in filter(None, names):
        module, rel = name.split('/OSGI-INF/', 1)
        if 'src/test/' not in module and 'test' not in Path(module).name.split('.'):
            modules[module][rel] = ET.parse(repo / name).getroot()
    for module, files in sorted(modules.items()):
        declared = {node.attrib['factoryPid'] for rel, root in files.items() if rel.startswith('metatype/')
                    for node in root.iter() if tag(node) == 'Designate' and 'factoryPid' in node.attrib}
        for rel, node in files.items():
            if tag(node) != 'component' or 'factory' in node.attrib or node.get('immediate') == 'true':
                continue
            if not any(tag(child) == 'service' for child in node):
                continue
            pids = node.get('configuration-pid', node.get('name', '')).split()
            for pid in sorted(declared.intersection(pids)):
                impl = next(child.get('class') for child in node if tag(child) == 'implementation')
                print(repo.name, module, pid, impl, rel, sep='\t')


for path in sorted(Path.cwd().iterdir()):
    if path.is_dir() and not path.name.startswith('.') and (path / '.git').exists():
        scan(path)
