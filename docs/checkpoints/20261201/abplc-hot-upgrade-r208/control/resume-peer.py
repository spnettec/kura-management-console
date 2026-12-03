"""Restore the independent simulator from the original shutdown readback."""
from cpppo.server.enip import client
from pathlib import Path
import ast
import sys

receipt = Path('/srv/yofc-r208/pause-peer-readback.log').read_text()
values = ast.literal_eval(receipt.split('PHASE park FAILURES 0 TRANSACTIONS ')[1].splitlines()[0])
assert values == [[208000], [20821], [208.75], [True]]
tags = ('Original', 'Counter', 'Ratio', 'Enabled')
if sys.argv[1] == 'restore':
    with Path('/var/lib/yofc-r208-resume-peer/restore-dispatched').open('x') as out:
        out.write(repr(values) + '\n')
    types = ('DINT', 'DINT', 'REAL', 'BOOL')
    writes = [f'{tag}=({kind}){int(value[0]) if kind == "BOOL" else value[0]}'
              for tag, kind, value in zip(tags, types, values)]
else:
    assert sys.argv[1] == 'read'
    writes = []
with client.connector(host='127.0.0.1', port=44818, timeout=3.0) as connection:
    failures, transactions = connection.process(
        operations=client.parse_operations(writes + list(tags)), depth=1, multiple=0,
        fragment=False, printing=True, timeout=3.0)
    assert failures == 0 and transactions[-4:] == values
    print('Original shutdown values:', transactions[-4:])
