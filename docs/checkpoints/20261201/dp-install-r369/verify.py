#!/usr/bin/env python3
"""R369: on the release set the AB PLC deployment package (the R208 artifact) was uploaded through the product's
deployment REST, loaded (bundle ACTIVE, driver factory registered), a Driver and an Asset were instantiated, the
package was uninstalled with both configurations kept, the container was cold-booted twice with the package absent,
the package was installed again with both instances coming back from the retained configuration, and the instances
were deleted. A legal Main was checked after every step. No device was read. Read-only."""
import hashlib
import os

here = os.path.dirname(os.path.abspath(__file__))
ev = os.path.join(here, 'evidence')
ROOT = '54:14898224'
DP = 'yofc-iot-apps-abplc'


def log(*parts):
    return open(os.path.join(ev, *parts), encoding='utf-8', errors='replace').read()


def content(label, needles):
    text = log(label + '.log')
    for needle in needles:
        assert needle in text, (label, needle)
    return text


rows = [line.split('\t') for line in log('exit-codes.tsv').splitlines() if line]
assert len(rows) == 25 and {label for label, rc in rows if rc != '0'} == {'dp-cold', 'dp-reinstall'}
assert len([label for label, rc in rows if rc == '0']) == 23
content('identity-anchor', ['e67d47fb8a58cc0fec469bd95cd8ecebb6ceb16f5dd3ce8355247c70fe4c1ecc  yofc-iot-apps-abplc_0.0.1-SNAPSHOT.dp', ROOT])
before = content('dp-before', ['packages: {}', 'bundles: 244; the DP bundle present: False', 'driver factory registered: False; instances tracked: set()', 'done before'])
content('dp-install', ['upload through POST /services/deploy/v2/_upload: HTTP 200 "REQUEST_RECEIVED"', "packages: {'yofc-iot-apps-abplc': '0.0.1.20261203134722'}",
                      'bundle com.yofc.iot.yofc-iot-apps-abplc: ACTIVE', 'driver factory registered: True',
                      'Registering metatype pid: etherip.driver.ABPlcDriver', 'Posting deployment package INSTALLED event: successful'])
inst = content('dp-instantiate', ['create the Driver and the Asset through POST /services/configuration/v2/factoryComponents: HTTP 200',
               "driver instance: {'hostIp': '127.0.0.1', 'port': 44818, 'slot': 0, 'kura.service.pid': 'r369-ab'}",
               "asset instance: {'driver.pid': 'r369-ab', 'kura.service.pid': 'r369-ab-asset'}", 'both instances tracked: True',
               'Activating AB-PLC Driver... Done', 'holds the Driver: True, the Asset: True'])
content('dp-uninstall', ['DELETE /services/deploy/v2/yofc-iot-apps-abplc: HTTP 200 "REQUEST_RECEIVED"', 'packages: {}; the DP bundle present: False; driver factory registered: False',
           "instances still tracked (components deregistered with the package): {'r369-ab-asset'}",
           'still holds the Driver configuration: True, the Asset configuration: True', 'Posting UNINSTALLED event for package yofc-iot-apps-abplc: successful'])
cold = content('dp-cold-3', ['packages: {}; the DP bundle present: False; driver factory registered: False',
               "instances tracked: {'r369-ab', 'r369-ab-asset'}", 'holds the Driver configuration: True, the Asset configuration: True', 'done cold'])
re = content('dp-reinstall-2', ['upload through POST /services/deploy/v2/_upload: HTTP 200 "REQUEST_RECEIVED"', 'awaited: the DP bundle ACTIVE again',
             'awaited: the driver factory registered again', 'awaited: the Driver instance back', 'awaited: the Asset instance back',
             'package yofc-iot-apps-abplc 0.0.1.20261203134722, bundle ACTIVE, driver factory True; both instances tracked again from the retained configuration: True',
             'Activating AB-PLC Driver... Done'])
content('dp-cleanup', ['delete the two instances: HTTP 200', 'instances tracked afterwards: set(); snapshot holds the Driver: False, the Asset: False',
           'packages: {}; the DP bundle present: False'])
for label in ('installed-main', 'main-after-install', 'main-after-instantiate', 'main-after-uninstall', 'main-after-cold', 'main-after-reinstall', 'main-after-cleanup'):
    content(label, ['Java Main ', 'Recovery HTTPS 200', ':14898224'])   # the Root inode; the device number changes across container boots
for label in ('dp-cold.log', 'dp-reinstall.log'):   # the two recorded failures and why
    text = log(label)
    assert '"status":"404"' in text, label
klog = log('guest', 'var', 'log', 'kura.log')
assert klog.count('Activating AB-PLC Driver... Done') == 2      # once per installation
assert klog.count('received package upload') == 2
for needle in ('removed container yofc-dp-install-r369-20261207', 'orbstack VMs identical', 'parallels VMs identical'):
    assert needle in log('container-removed.log'), needle
for n in ('diff-docker.txt', 'diff-orb.txt', 'diff-parallels.txt'):
    assert log(n).strip() == '', n
content('copy-out', ['guest files copied: 15', 'no package, deployment package or password file was copied'])
for line in open(os.path.join(here, 'SHA256SUMS'), encoding='utf-8').read().splitlines():
    digest, rel = line.split('  ', 1)
    assert hashlib.sha256(open(os.path.join(here, rel), 'rb').read()).hexdigest() == digest, rel

print('R369: on the release set the AB PLC deployment package was installed through the deployment REST, loaded, '
      'instantiated, uninstalled with its configuration kept, cold-booted twice absent, installed again with both '
      'instances back, and cleaned up; a legal Main after every step; 6/12')
