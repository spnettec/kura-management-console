# R376 phase 1: first install of every dependency-closed subset, readings after the installation boot and after each cold boot

Columns per boot: root device (same as in the installation boot, or CHANGED), verdict, publication failures / completions in the new Kura log lines, nft lines, outcome.

| subset | install | boots | installed set | bundles | REST probes | per boot (tag: device, verdict, failures/completions, nft lines, outcome) |
| --- | --- | --- | --- | --- | --- | --- |
| A | 0 | 2 | A | None | - | install-boot: same PASS 0/0 nft 0 no Networking: nothing published<br>cold-1: same PASS 0/0 nft 0 no Networking: nothing published |
| AC | 0 | 2 | AC | 216 | {"D": 404, "G": 404, "N": 404, "W": 404} | install-boot: same PASS 0/0 nft 0 no Networking: nothing published<br>cold-1: same PASS 0/0 nft 0 no Networking: nothing published |
| ACD | 0 | 2 | ACD | 220 | {"D": 200, "G": 404, "N": 404, "W": 404} | install-boot: same PASS 0/0 nft 0 no Networking: nothing published<br>cold-1: same PASS 0/0 nft 0 no Networking: nothing published |
| ACDW | 0 | 4 | ACDW | 232 | {"D": 200, "G": 404, "N": 404, "W": 200} | install-boot: same PASS 0/0 nft 0 no Networking: nothing published<br>cold-1: CHANGED PASS 0/0 nft 0 no Networking: nothing published<br>cold-2: CHANGED PASS 0/0 nft 0 no Networking: nothing published<br>cold-3: CHANGED PASS 0/0 nft 0 no Networking: nothing published |
| ACG | 0 | 2 | ACG | 218 | {"D": 404, "G": 302, "N": 404, "W": 404} | install-boot: same PASS 0/0 nft 0 no Networking: nothing published<br>cold-1: same PASS 0/0 nft 0 no Networking: nothing published |
| ACGD | 0 | 2 | ACGD | 222 | {"D": 200, "G": 302, "N": 404, "W": 404} | install-boot: same PASS 0/0 nft 0 no Networking: nothing published<br>cold-1: same PASS 0/0 nft 0 no Networking: nothing published |
| ACGDW | 0 | 3 | ACGDW | 234 | {"D": 200, "G": 302, "N": 404, "W": 200} | install-boot: same PASS 0/0 nft 0 no Networking: nothing published<br>cold-1: CHANGED PASS 0/0 nft 0 no Networking: nothing published<br>cold-2: same PASS 0/0 nft 0 no Networking: nothing published |
| ACGW | 0 | 2 | ACGW | 230 | {"D": 404, "G": 302, "N": 404, "W": 200} | install-boot: same PASS 0/0 nft 0 no Networking: nothing published<br>cold-1: same PASS 0/0 nft 0 no Networking: nothing published |
| ACN | 0 | 2 | ACN | 226 | {"D": 404, "G": 404, "N": 200, "W": 404} | install-boot: same PASS 0/5 nft 361 published<br>cold-1: same PASS 0/5 nft 361 published |
| ACND | 0 | 4 | ACND | 230 | {"D": 200, "G": 404, "N": 200, "W": 404} | install-boot: same PASS 0/5 nft 361 published<br>cold-1: CHANGED PASS 12/5 nft 0 refused<br>cold-2: CHANGED PASS 12/5 nft 0 refused<br>cold-3: same PASS 0/5 nft 361 published |
| ACNDW | 0 | 4 | ACNDW | 242 | {"D": 200, "G": 404, "N": 200, "W": 200} | install-boot: same PASS 0/5 nft 361 published<br>cold-1: CHANGED PASS 12/5 nft 0 refused<br>cold-2: CHANGED PASS 12/5 nft 0 refused<br>cold-3: CHANGED PASS 12/5 nft 0 refused |
| ACNG | 0 | 2 | ACNG | 228 | {"D": 404, "G": 302, "N": 200, "W": 404} | install-boot: same PASS 0/5 nft 361 published<br>cold-1: same PASS 0/5 nft 361 published |
| ACNGD | 0 | 4 | ACNGD | 232 | {"D": 200, "G": 302, "N": 200, "W": 404} | install-boot: same PASS 0/5 nft 361 published<br>cold-1: CHANGED PASS 12/5 nft 0 refused<br>cold-2: CHANGED PASS 12/5 nft 0 refused<br>cold-3: CHANGED PASS 12/5 nft 0 refused |
| ACNGDW | 0 | 4 | ACNGDW | 244 | {"D": 200, "G": 302, "N": 200, "W": 200} | install-boot: same PASS 0/5 nft 361 published<br>cold-1: CHANGED PASS 12/5 nft 0 refused<br>cold-2: CHANGED PASS 12/5 nft 0 refused<br>cold-3: CHANGED PASS 12/5 nft 0 refused |
| ACNGW | 0 | 4 | ACNGW | 240 | {"D": 404, "G": 302, "N": 200, "W": 200} | install-boot: same PASS 0/5 nft 361 published<br>cold-1: CHANGED PASS 12/5 nft 0 refused<br>cold-2: CHANGED PASS 12/5 nft 0 refused<br>cold-3: CHANGED PASS 12/5 nft 0 refused |
| ACNW | 0 | 2 | ACNW | 238 | {"D": 404, "G": 404, "N": 200, "W": 200} | install-boot: same PASS 0/5 nft 361 published<br>cold-1: same PASS 0/5 nft 361 published |
| ACW | 0 | 4 | ACW | 228 | {"D": 404, "G": 404, "N": 404, "W": 200} | install-boot: same PASS 0/0 nft 0 no Networking: nothing published<br>cold-1: CHANGED PASS 0/0 nft 0 no Networking: nothing published<br>cold-2: CHANGED PASS 0/0 nft 0 no Networking: nothing published<br>cold-3: CHANGED PASS 0/0 nft 0 no Networking: nothing published |
| C | 0 | 2 | C | 215 | {"D": 404, "G": 404, "N": 404, "W": 404} | install-boot: same PASS 0/0 nft 0 no Networking: nothing published<br>cold-1: same PASS 0/0 nft 0 no Networking: nothing published |
| CD | 0 | 2 | CD | 219 | {"D": 200, "G": 404, "N": 404, "W": 404} | install-boot: same PASS 0/0 nft 0 no Networking: nothing published<br>cold-1: same PASS 0/0 nft 0 no Networking: nothing published |
| CDW | 0 | 4 | CDW | 231 | {"D": 200, "G": 404, "N": 404, "W": 200} | install-boot: same PASS 0/0 nft 0 no Networking: nothing published<br>cold-1: CHANGED PASS 0/0 nft 0 no Networking: nothing published<br>cold-2: CHANGED PASS 0/0 nft 0 no Networking: nothing published<br>cold-3: same PASS 0/0 nft 0 no Networking: nothing published |
| CG | 0 | 2 | CG | 217 | {"D": 404, "G": 302, "N": 404, "W": 404} | install-boot: same PASS 0/0 nft 0 no Networking: nothing published<br>cold-1: same PASS 0/0 nft 0 no Networking: nothing published |
| CGD | 0 | 2 | CGD | 221 | {"D": 200, "G": 302, "N": 404, "W": 404} | install-boot: same PASS 0/0 nft 0 no Networking: nothing published<br>cold-1: same PASS 0/0 nft 0 no Networking: nothing published |
| CGDW | 0 | 4 | CGDW | 233 | {"D": 200, "G": 302, "N": 404, "W": 200} | install-boot: same PASS 0/0 nft 0 no Networking: nothing published<br>cold-1: CHANGED PASS 0/0 nft 0 no Networking: nothing published<br>cold-2: CHANGED PASS 0/0 nft 0 no Networking: nothing published<br>cold-3: CHANGED PASS 0/0 nft 0 no Networking: nothing published |
| CGW | 0 | 4 | CGW | 229 | {"D": 404, "G": 302, "N": 404, "W": 200} | install-boot: same PASS 0/0 nft 0 no Networking: nothing published<br>cold-1: CHANGED PASS 0/0 nft 0 no Networking: nothing published<br>cold-2: CHANGED PASS 0/0 nft 0 no Networking: nothing published<br>cold-3: CHANGED PASS 0/0 nft 0 no Networking: nothing published |
| CN | 0 | 2 | CN | 225 | {"D": 404, "G": 404, "N": 200, "W": 404} | install-boot: same PASS 0/5 nft 361 published<br>cold-1: same PASS 0/5 nft 361 published |
| CND | 0 | 2 | CND | 229 | {"D": 200, "G": 404, "N": 200, "W": 404} | install-boot: same PASS 0/5 nft 361 published<br>cold-1: same PASS 0/5 nft 361 published |
| CNDW | 0 | 2 | CNDW | 241 | {"D": 200, "G": 404, "N": 200, "W": 200} | install-boot: same PASS 0/5 nft 361 published<br>cold-1: same PASS 0/5 nft 361 published |
| CNG | 0 | 2 | CNG | 227 | {"D": 404, "G": 302, "N": 200, "W": 404} | install-boot: same PASS 0/5 nft 361 published<br>cold-1: same PASS 0/5 nft 361 published |
| CNGD | 0 | 4 | CNGD | 231 | {"D": 200, "G": 302, "N": 200, "W": 404} | install-boot: same PASS 0/5 nft 361 published<br>cold-1: CHANGED PASS 12/5 nft 0 refused<br>cold-2: CHANGED PASS 12/5 nft 0 refused<br>cold-3: same PASS 0/5 nft 361 published |
| CNGDW | 0 | 4 | CNGDW | 243 | {"D": 200, "G": 302, "N": 200, "W": 200} | install-boot: same PASS 0/5 nft 361 published<br>cold-1: CHANGED PASS 12/5 nft 0 refused<br>cold-2: CHANGED PASS 12/5 nft 0 refused<br>cold-3: CHANGED PASS 12/5 nft 0 refused |
| CNGW | 0 | 2 | CNGW | 239 | {"D": 404, "G": 302, "N": 200, "W": 200} | install-boot: same PASS 0/5 nft 361 published<br>cold-1: same PASS 0/5 nft 361 published |
| CNW | 0 | 2 | CNW | 237 | {"D": 404, "G": 404, "N": 200, "W": 200} | install-boot: same PASS 0/5 nft 361 published<br>cold-1: same PASS 0/5 nft 361 published |
| CW | 0 | 4 | CW | 227 | {"D": 404, "G": 404, "N": 404, "W": 200} | install-boot: same PASS 0/0 nft 0 no Networking: nothing published<br>cold-1: CHANGED PASS 0/0 nft 0 no Networking: nothing published<br>cold-2: CHANGED PASS 0/0 nft 0 no Networking: nothing published<br>cold-3: CHANGED PASS 0/0 nft 0 no Networking: nothing published |

## Cold boots of the subsets that include Networking (30)
- root device number **the same** as the installation boot: 11 cold boots, published 11, refused 0
- root device number **changed**: 19 cold boots, published 0, refused 19
- any other outcome: []

A refused boot is the R374 mechanism: the publication Root scope includes the root device number. The driver repeats a cold boot (at most twice) when the device number changed, so changed boots are over-represented.

## Subsets without Networking (17): nothing is published in any boot (nft 0 lines, 0 failures)

## Installation boots: 33; published at the reading 16, not yet complete at the reading 0, refused 0
