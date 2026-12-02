#!/usr/bin/env python3
"""Verify exact test resource identities before installation or snapshot restore."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import uuid


def run(*args):
    return subprocess.run(args, check=True, stdout=subprocess.PIPE,
                          text=True, timeout=20).stdout


def fields(output):
    return dict(tuple(part.strip() for part in row.split(':', 1))
                for row in output.splitlines() if ':' in row)


def canonical_id(value):
    if not re.fullmatch(r'\{[0-9a-fA-F-]{36}\}', value):
        raise ValueError('Parallels identity must be a brace-delimited UUID')
    return '{'+str(uuid.UUID(value[1:-1]))+'}'


def parallels(vm, snapshot, expected_home, query=run):
    vm, snapshot = canonical_id(vm), canonical_id(snapshot)
    home = Path(expected_home)
    if not home.is_absolute() or home.suffix != '.pvm':
        raise ValueError('An absolute acceptance VM .pvm path is required')
    info = fields(query('prlctl', 'list', '-a', '-i', vm))
    if info.get('ID') != vm or Path(info.get('Home', '')).resolve() != home.resolve():
        raise ValueError('Parallels UUID and acceptance VM directory differ')
    if info.get('State') != 'stopped':
        raise ValueError('Acceptance VM must be fully stopped')
    snapshots = json.loads(query('prlctl', 'snapshot-list', vm, '-j'))
    selected = snapshots.get(snapshot)
    if not isinstance(selected, dict) or selected.get('state') != 'poweroff':
        raise ValueError('Expected a cold snapshot of the exact acceptance VM')
    return {'id': vm, 'name': info.get('Name'), 'home': str(home.resolve()),
            'state': 'stopped', 'snapshot': snapshot, 'snapshotName': selected.get('name'),
            'snapshotState': 'poweroff', 'snapshotCurrent': selected.get('current') is True}


def inventory(orb, containers, volumes, networks, query=run):
    machines = {row.split()[0] for row in query('orbctl', 'list').splitlines() if row.strip()}
    context = query('docker', 'context', 'show').strip()
    if context!='orbstack':
        raise ValueError('Select the local OrbStack Docker context before preparing this topology')
    docker = ('docker', '--context', context)
    all_containers = [row.split('\t', 1) for row in
                      query(*docker, 'ps', '-a', '--no-trunc', '--format', '{{.ID}}\t{{.Names}}').splitlines()]
    existing_volumes = set(query(*docker, 'volume', 'ls', '--format', '{{.Name}}').splitlines())
    existing_networks = set(query(*docker, 'network', 'ls', '--format', '{{.Name}}').splitlines())
    selected_volumes = []
    for name in sorted(existing_volumes.intersection(volumes)):
        details = json.loads(query(*docker, 'volume', 'inspect', name))[0]
        labels = details.get('Labels') or {}
        consumers = query(*docker, 'ps', '-a', '--no-trunc', '--filter', 'volume='+name,
                          '--format', '{{.ID}}\t{{.Names}}').splitlines()
        selected_volumes.append({'name': name, 'driver': details['Driver'], 'consumers': consumers,
                                 'composeProject': labels.get('com.docker.compose.project'),
                                 'acceptanceRun': labels.get('com.yofc.acceptance.run')})
    selected_containers = []
    for identity, name in all_containers:
        if name in containers:
            selected_containers.append({'id': identity, 'name': name})
    selected_machines = []
    for name in sorted(machines.intersection(orb)):
        record = fields(query('orbctl', 'info', name))
        if record.get('Name') != name or not record.get('ID'):
            raise ValueError('OrbStack inventory changed while observing '+name)
        selected_machines.append({'id': record['ID'], 'name': name, 'state': record['State']})
    return {'dockerContext': context,
            'requested': {'orb': orb, 'containers': containers, 'volumes': volumes, 'networks': networks},
            'orb': selected_machines, 'containers': selected_containers, 'volumes': selected_volumes,
            'networks': sorted(existing_networks.intersection(networks))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--orb', action='append', default=[])
    parser.add_argument('--container', action='append', default=[])
    parser.add_argument('--volume', action='append', default=[])
    parser.add_argument('--network', action='append', default=[])
    parser.add_argument('--vm-uuid')
    parser.add_argument('--snapshot')
    parser.add_argument('--vm-home')
    parser.add_argument('--require-current-snapshot', action='store_true')
    args = parser.parse_args()
    result = {}
    try:
        supplied = (args.vm_uuid, args.snapshot, args.vm_home)
        if any(supplied) or args.require_current_snapshot:
            if not all(supplied):
                raise ValueError('Supply the VM UUID, snapshot UUID and acceptance VM directory together')
            result['parallels'] = parallels(*supplied)
            if args.require_current_snapshot and not result['parallels']['snapshotCurrent']:
                raise ValueError('The selected cold snapshot is not current after restore')
        if any((args.orb, args.container, args.volume, args.network)):
            result['inventory'] = inventory(args.orb, args.container, args.volume, args.network)
            collisions = result['inventory']
            if any(collisions[key] for key in ('orb','containers','volumes','networks')):
                raise ValueError('Existing resources occupy requested names. Use fresh names and preserve these resources')
        if not result:
            raise ValueError('Specify the test resources to check')
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        result['error'] = str(error)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 1
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
