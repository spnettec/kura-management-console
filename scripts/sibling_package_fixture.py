# Copyright (c) 2026 YOFC IOT and others
# SPDX-License-Identifier: EPL-2.0
"""Prepare maintainer scripts and their Core dependencies in a fresh test container."""
import importlib
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile


WORKSPACE = Path(__file__).resolve().parents[2]
CORE = WORKSPACE / 'kura/kura/distrib/src/main/resources'
NETWORK = WORKSPACE / 'kura-networking/distrib'
FIREWALL = WORKSPACE / 'kura-networking/distrib-firewall'
DEPLOYMENT = WORKSPACE / 'kura-deployment/distrib'


def run_container(script, distributions):
    script = Path(script).resolve()
    common = script.with_name('test_sibling_package_security.py')
    image = 'yofc-kura-sibling-package-tests:ubuntu24.04'
    with tempfile.TemporaryDirectory(prefix='sibling-test-image-') as directory:
        shutil.copyfile(common.with_suffix('.Dockerfile'), Path(directory) / 'Dockerfile')
        subprocess.run(['docker', 'build', '-t', image, directory], check=True)
    command = ['docker', 'run', '--rm', '--network', 'none']
    inputs = {script, common, Path(__file__).resolve(), *distributions,
              CORE / 'unfiltered/pkg/bin', CORE / 'unfiltered/pkg/install', CORE / 'filtered/pkg/install/kura.service'}
    for path in sorted(inputs):
        command += ['--mount', f'type=bind,src={path},dst=/workspace/{path.relative_to(WORKSPACE)},readonly']
    command += [image, 'python3', '-B', '/workspace/' + str(script.relative_to(WORKSPACE)), '--linux']
    return subprocess.run(command).returncode


def install_core_fixture(tmp):
    # Register actual broker files with dpkg. No Core maintainer script or service runs.
    home = tmp / 'core'
    for directory in ('bin', 'install'):
        shutil.copytree(CORE / 'unfiltered/pkg' / directory, home / directory)
    shutil.copyfile(CORE / 'filtered/pkg/install/kura.service', home / 'install/kura.service')
    (home / 'libexec').mkdir()
    package = tmp / 'package'
    units = package / 'usr/lib/systemd/system'
    units.mkdir(parents=True)
    sys.path.insert(0, str(home / 'bin'))
    try:
        for actor in ('modem-driver', 'modem-reset', 'dhcp-service', 'bind-service'):
            module = importlib.import_module('kura_' + actor.replace('-', '_'))
            module.package_cohort(home)
            shutil.copytree(home / 'libexec' / actor, package / 'usr/libexec' / ('kura-' + actor))
            for suffix in ('.socket', '@.service'):
                shutil.copyfile(home / 'install' / ('kura-' + actor + suffix), units / ('kura-' + actor + suffix))
    finally:
        sys.path.pop(0)
    unpack(package, 'kura-core')


def unpack(package, name):
    (package / 'DEBIAN').mkdir(parents=True)
    (package / 'DEBIAN/control').write_text(
        f'Package: {name}\nVersion: 0~fixture\nArchitecture: all\n'
        'Maintainer: Kura tests <fixture@example.invalid>\nDescription: Disposable package fixture\n')
    deb = package.with_suffix('.deb')
    subprocess.run(['dpkg-deb', '--build', package, deb], check=True)
    subprocess.run(['dpkg', '--no-triggers', '--unpack', deb], check=True)


def embed(target, token, body):
    content = target.read_text()
    if content.count(token) != 1:
        raise ValueError(f'Unexpected placeholder in {target.name}: {token}')
    target.write_text(content.replace(token, body))


def prepare_hooks(tmp, firewall_only):
    if os.geteuid() != 0 or not Path('/.dockerenv').exists():
        raise RuntimeError('Native package tests require a new disposable Docker container')
    for path in ('/etc/kura', '/etc/sysconfig/iptables', '/etc/sysconfig/ip6tables',
                 '/var/lib/kura-key-service', '/var/lib/kura-networking',
                 '/var/lib/kura-legacy-firewall', '/usr/libexec/kura-filemove', '/opt/eclipse'):
        if os.path.lexists(path):
            raise RuntimeError('Never adopt an installed gateway: ' + path)
    for name in ('kura-core', 'kura-networking', 'kura-firewall-only'):
        if subprocess.run(['dpkg-query', '-W', name], capture_output=True).returncode != 1:
            raise RuntimeError('Expected no previous package: ' + name)
    controls = assemble_hooks(tmp / 'controls', firewall_only)
    install_core_fixture(tmp)
    if not firewall_only:
        # NM retention checks the package's conffile list even when the list is empty.
        unpack(tmp / 'networking', 'kura-networking')
    return controls


def assemble_hooks(controls, firewall_only):
    """Apply the package-time substitutions to temporary copies of the templates."""
    shutil.copytree((FIREWALL if firewall_only else NETWORK) / 'deb/control', controls)
    scripts = NETWORK / 'src/main/resources/scripts'
    builder = runpy.run_path(str(NETWORK / 'prepare-modem-provider.py'))
    builder['embed_preinst'](controls / 'preinst', require_location=not firewall_only,
                             require_dhcp=not firewall_only, require_bind=not firewall_only)
    embed(controls / 'postrm', 'false # KURA_EMBED_SIBLING_REGISTRY', (scripts / 'sibling_registry.sh').read_text().rstrip())
    if firewall_only:
        for hook in ('prerm', 'postinst', 'postrm'):
            embed(controls / hook, 'raise RuntimeError("Firewall launcher removal helper was not embedded")',
                  (FIREWALL / 'firewall-launcher-removal.py').read_text().rstrip())
    builder['embed_firewall_maintenance'](controls)
    # dpkg invokes the paired .postrm from .postinst and .prerm using this filename.
    package = 'kura-firewall-only' if firewall_only else 'kura-networking'
    for hook in ('preinst', 'postinst', 'prerm', 'postrm'):
        (controls / hook).rename(controls / f'{package}.{hook}')
    if not firewall_only:
        postrm = controls / 'kura-deployment.postrm'
        shutil.copyfile(DEPLOYMENT / 'deb/control/postrm', postrm)
        main_gate = DEPLOYMENT / 'src/main/resources/filemove/main_maintenance.py'
        embed(postrm, '@KURA_DEPLOYMENT_MAIN_GATE@', main_gate.read_text())
    return controls
