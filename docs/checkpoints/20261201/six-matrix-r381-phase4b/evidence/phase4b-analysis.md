# R381 phase 4b: each package of the subset upgraded with its maintainer scripts interrupted, a cold boot in that state, then configured

| subset | package | method | stop exit | state reached | reading in the interrupted state | resume exit | reading after the resume | note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AC | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| AC | A | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACD | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACD | D | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACD | A | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACDW | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACDW | D | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACDW | W | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACDW | A | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACG | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACG | G | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACG | A | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACGD | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACGD | G | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACGD | D | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACGD | A | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACGDW | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACGDW | G | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACGDW | D | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACGDW | W | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACGDW | A | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACGW | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACGW | G | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACGW | W | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACGW | A | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACN | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACN | N | registry lock held, postinst gives up | 0 | half-configured 380 | PASS | 0 | PASS |  |
| ACN | A | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACND | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACND | N | registry lock held, postinst gives up | 0 | half-configured 380 | PASS | 0 | PASS |  |
| ACND | D | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACND | A | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACNDW | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACNDW | N | registry lock held, postinst gives up | 0 | half-configured 380 | PASS | 0 | PASS |  |
| ACNDW | D | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACNDW | W | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACNDW | A | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACNG | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACNG | N | registry lock held, postinst gives up | 0 | half-configured 380 | PASS | 0 | PASS |  |
| ACNG | G | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACNG | A | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACNGD | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACNGD | N | registry lock held, postinst gives up | 0 | half-configured 380 | PASS | 0 | PASS |  |
| ACNGD | G | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACNGD | D | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACNGD | A | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACNGDW | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACNGDW | N | registry lock held, postinst gives up | 0 | half-configured 380 | PASS | 0 | PASS |  |
| ACNGDW | G | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACNGDW | D | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACNGDW | W | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACNGDW | A | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACNGW | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACNGW | N | registry lock held, postinst gives up | 0 | half-configured 380 | PASS | 0 | PASS |  |
| ACNGW | G | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACNGW | W | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACNGW | A | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACNW | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACNW | N | registry lock held, postinst gives up | 0 | half-configured 380 | PASS | 0 | PASS |  |
| ACNW | W | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACNW | A | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACW | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| ACW | W | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| ACW | A | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| C | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| CD | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| CD | D | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CDW | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| CDW | D | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CDW | W | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CG | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| CG | G | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CGD | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| CGD | G | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CGD | D | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CGDW | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| CGDW | G | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CGDW | D | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CGDW | W | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CGW | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| CGW | G | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CGW | W | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CN | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| CN | N | registry lock held, postinst gives up | 0 | half-configured 380 | PASS | 0 | PASS |  |
| CND | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| CND | N | registry lock held, postinst gives up | 0 | half-configured 380 | PASS | 0 | PASS |  |
| CND | D | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CNDW | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| CNDW | N | registry lock held, postinst gives up | 0 | half-configured 380 | PASS | 0 | PASS |  |
| CNDW | D | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CNDW | W | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CNG | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| CNG | N | registry lock held, postinst gives up | 0 | half-configured 380 | PASS | 0 | PASS |  |
| CNG | G | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CNGD | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| CNGD | N | registry lock held, postinst gives up | 0 | half-configured 380 | PASS | 0 | PASS |  |
| CNGD | G | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CNGD | D | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CNGDW | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| CNGDW | N | registry lock held, postinst gives up | 0 | half-configured 380 | PASS | 0 | PASS |  |
| CNGDW | G | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CNGDW | D | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CNGDW | W | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CNGW | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| CNGW | N | registry lock held, postinst gives up | 0 | half-configured 380 | PASS | 0 | PASS |  |
| CNGW | G | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CNGW | W | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CNW | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| CNW | N | registry lock held, postinst gives up | 0 | half-configured 380 | PASS | 0 | PASS |  |
| CNW | W | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |
| CW | C | unpack | 0 | unpacked 1 | PASS | 0 | PASS |  |
| CW | W | registry lock held, postinst gives up | 0 | half-configured 354 | PASS | 0 | PASS |  |

## Final cold boot of each subset (every package at its successor)

| subset | first final boot closed | paired at the end | readings | error |
| --- | --- | --- | --- | --- |
| A | False | False | ['PASS', 'PASS'] |  |
| AC | False | True | ['PASS', 'PASS'] |  |
| ACD | False | True | ['PASS', 'PASS'] |  |
| ACDW | False | True | ['PASS', 'PASS'] |  |
| ACG | False | True | ['PASS', 'PASS'] |  |
| ACGD | False | True | ['PASS', 'PASS'] |  |
| ACGDW | False | True | ['PASS', 'PASS'] |  |
| ACGW | False | True | ['PASS', 'PASS'] |  |
| ACN | True | True | ['PASS', 'PASS', 'PASS'] |  |
| ACND | False | True | ['PASS', 'PASS'] |  |
| ACNDW | False | True | ['PASS', 'PASS'] |  |
| ACNG | False | True | ['PASS', 'PASS'] |  |
| ACNGD | False | True | ['PASS', 'PASS'] |  |
| ACNGDW | False | True | ['PASS', 'PASS'] |  |
| ACNGW | False | True | ['PASS', 'PASS'] |  |
| ACNW | False | True | ['PASS', 'PASS'] |  |
| ACW | False | True | ['PASS', 'PASS'] |  |
| C | False | True | ['PASS', 'PASS'] |  |
| CD | False | True | ['PASS', 'PASS'] |  |
| CDW | False | True | ['PASS', 'PASS'] |  |
| CG | False | True | ['PASS', 'PASS'] |  |
| CGD | False | True | ['PASS', 'PASS'] |  |
| CGDW | False | True | ['PASS', 'PASS'] |  |
| CGW | False | True | ['PASS', 'PASS'] |  |
| CN | False | True | ['PASS', 'PASS'] |  |
| CND | False | True | ['PASS', 'PASS'] |  |
| CNDW | False | True | ['PASS', 'PASS'] |  |
| CNG | False | True | ['PASS', 'PASS'] |  |
| CNGD | False | True | ['PASS', 'PASS'] |  |
| CNGDW | False | True | ['PASS', 'PASS'] |  |
| CNGW | False | True | ['PASS', 'PASS'] |  |
| CNW | False | True | ['PASS', 'PASS'] |  |
| CW | False | True | ['PASS', 'PASS'] |  |

## Totals: 112 package steps; stopped as intended 112 (reading PASS 112); resumed 112 (reading PASS 112); blocked by the root device number 0
