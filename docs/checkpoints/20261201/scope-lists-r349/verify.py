#!/usr/bin/env python3
"""R349: the release Core deb contains exactly two keystore factories, and the release GWT jar lists the editor panels
used as the proposed group-5 inventory. No runtime claim."""
import os
here = os.path.dirname(os.path.abspath(__file__))
def text(name):
    return open(os.path.join(here, 'evidence', name), encoding='utf-8').read()
deb = text('r349-input-debs.sha256')
assert '563cf2f18912957faceb17f72f34d0ea7d94d70c1d3dd563ab3eb4c80598afaa' in deb
assert '6ee7203d6325328878b66aca4c2f064b127d4467dc7f54e381695062a2b54176' in deb
ks = text('r349-keystore-factories.tsv').splitlines()
assert len(ks) == 2
assert any('FilesystemKeystoreServiceImpl' in line and 'ads=12' in line for line in ks)
assert any('PKCS11KeystoreServiceImpl' in line and 'ads=16' in line for line in ks)
panels = [l for l in text('r349-gwt-panels.txt').splitlines() if l.strip()]
assert len(panels) == 66
for needle in ('ui/network/NetworkPanelUi.ui.xml', 'ui/firewall/OpenPortsTabUi.ui.xml',
               'ui/firewall/NatIPv6TabUi.ui.xml', 'ui/drivers/assets/DriversAndAssetsUi.ui.xml',
               'ui/cloudconnection/CloudConnectionsUi.ui.xml', 'ui/wires/WiresPanelUi.ui.xml',
               'ui/security/KeyPairTabUi.ui.xml', 'ui/network/TabWirelessUi.ui.xml',
               'ui/network/TabModemUi.ui.xml'):
    assert any(p.endswith(needle) for p in panels), needle
readme = open(os.path.join(here, 'README.md'), encoding='utf-8').read()
for needle in ('发行 Core 里只有两个', 'R224', '11 个', '66 个', '6/12'):
    assert needle in readme, needle
print('R349: release Core has two keystore factories; release GWT has 66 editor panels; R224 cross-boot is covered by signed #5/#6; 6/12')
