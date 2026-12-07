# R376 phase 3: each package of the subset purged on its own (the others stay), a cold boot without it, then installed again

| subset | install | package | purge | reading without it | reinstall | reading after the reinstall | note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | 0 | A | 0 | PASS | 0 | PASS |  |
| A | 0 | final cold boot | | | | PASS | Root 44:15537772 |
| AC | 0 | A | 0 | PASS | 0 | PASS |  |
| AC | 0 | C | 0 | PASS | 0 | PASS |  |
| AC | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15538371 Root 44:15538371 Root 44:15538371 |
| ACD | 0 | A | 0 | PASS | 0 | PASS |  |
| ACD | 0 | D | 0 | PASS | 0 | PASS |  |
| ACD | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15320990 Root 44:15320990 Root 44:15320990 |
| ACDW | 0 | A | 0 | PASS | 0 | PASS |  |
| ACDW | 0 | W | 0 | PASS | 0 | PASS |  |
| ACDW | 0 | D | 0 | PASS | 0 | PASS |  |
| ACDW | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15359808 Root 44:15359808 Root 44:15359808 |
| ACG | 0 | A | 0 | PASS | 0 | PASS |  |
| ACG | 0 | G | 0 | PASS | 0 | PASS |  |
| ACG | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15312506 Root 44:15312506 Root 44:15312506 |
| ACGD | 0 | A | 0 | PASS | 0 | PASS |  |
| ACGD | 0 | D | 0 | PASS | 0 | PASS |  |
| ACGD | 0 | G | 0 | PASS | 0 | PASS |  |
| ACGD | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15331671 Root 44:15331671 Root 44:15331671 |
| ACGDW | 0 | A | 0 | PASS | 0 | PASS |  |
| ACGDW | 0 | W | 0 | PASS | 0 | PASS |  |
| ACGDW | 0 | D | 0 | PASS | 0 | PASS |  |
| ACGDW | 0 | G | 0 | PASS | 0 | PASS |  |
| ACGDW | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15369522 Root 44:15369522 Root 44:15369522 |
| ACGW | 0 | A | 0 | PASS | 0 | PASS |  |
| ACGW | 0 | W | 0 | PASS | 0 | PASS |  |
| ACGW | 0 | G | 0 | PASS | 0 | PASS |  |
| ACGW | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15350155 Root 44:15350155 Root 44:15350155 |
| ACN | 0 | A | 0 | PASS | 0 | PASS |  |
| ACN | 0 | N | 0 | FAIL agent activating | 0 | PASS |  |
| ACN | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15308396 Root 54:15308396 Root 44:15308396 |
| ACND | 0 | A | 0 | PASS | 0 | PASS |  |
| ACND | 0 | D | 0 | PASS | 0 | PASS |  |
| ACND | 0 | N | 0 | FAIL agent activating | 0 | PASS |  |
| ACND | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15326591 Root 44:15326591 Root 44:15326591 |
| ACNDW | 0 | A | 0 | PASS | 0 | PASS |  |
| ACNDW | 0 | W | 0 | PASS | 0 | PASS |  |
| ACNDW | 0 | D | 0 | PASS | 0 | PASS |  |
| ACNDW | 0 | N | 0 | FAIL agent activating | 0 | PASS |  |
| ACNDW | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15363663 Root 44:15363663 Root 44:15363663 |
| ACNG | 0 | A | 0 | PASS | 0 | PASS |  |
| ACNG | 0 | G | 0 | PASS | 0 | PASS |  |
| ACNG | 0 | N | 0 | FAIL agent activating | 0 | PASS |  |
| ACNG | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15315856 Root 44:15315856 Root 44:15315856 |
| ACNGD | 0 | A | 0 | PASS | 0 | PASS |  |
| ACNGD | 0 | D | 0 | PASS | 0 | PASS |  |
| ACNGD | 0 | G | 0 | PASS | 0 | PASS |  |
| ACNGD | 0 | N | 0 | FAIL agent activating | 0 | PASS |  |
| ACNGD | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15335742 Root 44:15335742 Root 44:15335742 |
| ACNGDW | 0 | A | 0 | PASS | 0 | PASS |  |
| ACNGDW | 0 | W | 0 | PASS | 0 | PASS |  |
| ACNGDW | 0 | D | 0 | PASS | 0 | PASS |  |
| ACNGDW | 0 | G | 0 | PASS | 0 | PASS |  |
| ACNGDW | 0 | N | 0 | FAIL agent activating | 0 | PASS |  |
| ACNGDW | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15374016 Root 49:15374016 Root 44:15374016 |
| ACNGW | 0 | A | 0 | PASS | 0 | PASS |  |
| ACNGW | 0 | W | 0 | PASS | 0 | PASS |  |
| ACNGW | 0 | G | 0 | PASS | 0 | PASS |  |
| ACNGW | 0 | N | 0 | FAIL agent activating | 0 | PASS |  |
| ACNGW | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15354054 Root 44:15354054 Root 44:15354054 |
| ACNW | 0 | A | 0 | PASS | 0 | PASS |  |
| ACNW | 0 | W | 0 | PASS | 0 | PASS |  |
| ACNW | 0 | N | 0 | FAIL agent activating | 0 | PASS |  |
| ACNW | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15345266 Root 44:15345266 Root 44:15345266 |
| ACW | 0 | A | 0 | PASS | 0 | PASS |  |
| ACW | 0 | W | 0 | PASS | 0 | PASS |  |
| ACW | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15341976 Root 44:15341976 Root 44:15341976 |
| C | 0 | C | 0 | PASS | 0 | PASS |  |
| C | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 49:15188827 Root 49:15188827 Root 49:15188827 |
| CD | 0 | D | 0 | PASS | 0 | PASS |  |
| CD | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15201213 Root 44:15201213 Root 44:15201213 |
| CDW | 0 | W | 0 | PASS | 0 | PASS |  |
| CDW | 0 | D | 0 | PASS | 0 | PASS |  |
| CDW | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15234825 Root 44:15234825 Root 44:15234825 |
| CG | 0 | G | 0 | PASS | 0 | PASS |  |
| CG | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 62:15194818 Root 49:15194818 Root 49:15194818 |
| CGD | 0 | D | 0 | PASS | 0 | PASS |  |
| CGD | 0 | G | 0 | PASS | 0 | PASS |  |
| CGD | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15208339 Root 44:15208339 Root 44:15208339 |
| CGDW | 0 | W | 0 | PASS | 0 | PASS |  |
| CGDW | 0 | D | 0 | PASS | 0 | PASS |  |
| CGDW | 0 | G | 0 | PASS | 0 | PASS |  |
| CGDW | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15242938 Root 44:15242938 Root 44:15242938 |
| CGW | 0 | W | 0 | PASS | 0 | PASS |  |
| CGW | 0 | G | 0 | PASS | 0 | PASS |  |
| CGW | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15224839 Root 44:15224839 Root 44:15224839 |
| CN | 0 | N | 0 | PASS | 0 | PASS |  |
| CN | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15191944 Root 44:15191944 Root 44:15191944 |
| CND | 0 | D | 0 | PASS | 0 | PASS |  |
| CND | 0 | N | 0 | PASS | 0 | PASS |  |
| CND | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15294483 Root 44:15294483 Root 44:15294483 |
| CNDW | 0 | W | 0 | PASS | 0 | PASS |  |
| CNDW | 0 | D | 0 | PASS | 0 | PASS |  |
| CNDW | 0 | N | 0 | PASS | 0 | PASS |  |
| CNDW | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15238073 Root 44:15238073 Root 44:15238073 |
| CNG | 0 | G | 0 | PASS | 0 | PASS |  |
| CNG | 0 | N | 0 | PASS | 0 | PASS |  |
| CNG | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15197722 Root 44:15197722 Root 75:15197722 |
| CNGD | 0 | D | 0 | PASS | 0 | PASS |  |
| CNGD | 0 | G | 0 | PASS | 0 | PASS |  |
| CNGD | 0 | N | 0 | PASS | 0 | PASS |  |
| CNGD | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15213136 Root 44:15213136 Root 44:15213136 |
| CNGDW | 0 | W | 0 | PASS | 0 | PASS |  |
| CNGDW | 0 | D | 0 | PASS | 0 | PASS |  |
| CNGDW | 0 | G | 0 | PASS | 0 | PASS |  |
| CNGDW | 0 | N | 0 | PASS | 0 | PASS |  |
| CNGDW | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15298576 Root 44:15298576 Root 44:15298576 |
| CNGW | 0 | W | 0 | PASS | 0 | PASS |  |
| CNGW | 0 | G | 0 | PASS | 0 | PASS |  |
| CNGW | 0 | N | 0 | PASS | 0 | PASS |  |
| CNGW | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15228134 Root 44:15228134 Root 44:15228134 |
| CNW | 0 | W | 0 | PASS | 0 | PASS |  |
| CNW | 0 | N | 0 | PASS | 0 | PASS |  |
| CNW | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15220758 Root 44:15220758 Root 44:15220758 |
| CW | 0 | W | 0 | PASS | 0 | PASS |  |
| CW | 0 | final cold boot | | | | PASS<br>PASS<br>PASS | Root 44:15218076 Root 44:15218076 Root 44:15218076 |

## Totals: 83 package steps; purged 83; reinstalled 83; readings 166 of which PASS 158
