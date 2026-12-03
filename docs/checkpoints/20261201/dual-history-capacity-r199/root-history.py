import json
import os
from pathlib import Path
from secrets import token_hex
import socket
import sys
from uuid import uuid4

sys.path.insert(0, '/opt/eclipse/kura/bin')
from kura_key_service import SOCKET, decode, peer, read_frame, send_frame


def emit(value):
    print(json.dumps(value,sort_keys=True),flush=True)


def root_admin(request):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.settimeout(30)
        conn.connect(SOCKET)
        assert peer(conn)[1] == 0
        send_frame(conn, request)
        conn.shutdown(socket.SHUT_WR)
        result=decode(read_frame(conn))
        assert conn.recv(1)==b''
        return result


def simulate_available_request(number, namespace):
    operation=str(uuid4())
    admission=str(uuid4())
    emit({'step':'begin-reservation','number':number,'operationId':operation,'admissionId':admission})
    intent={'schema':1,'action':'backup-create','operationId':operation,'passphrase':token_hex(24)}
    frame={'schema':1,'action':'sender-reserve','admissionId':admission,'source':'local-admin',
           'namespaceSha256':namespace,'request':intent}
    reserved=root_admin(frame)
    if number==257:
        assert reserved=={'schema':1,'error':'CAPACITY'},reserved
        emit({'step':'capacity-control','number':number,'operationId':operation,'admissionId':admission,
              'response':reserved})
        return
    assert reserved['state']=='RESERVED' and reserved['newlyReserved'],reserved
    assert reserved['nativeOperationId']==operation and reserved['admissionId']==admission
    close={key:frame[key] for key in ('schema','admissionId','source','namespaceSha256')}
    close['action']='sender-admission-close'
    closed=root_admin(close)
    assert closed['state']=='NOT_ADMITTED' and not closed['newlyReserved'],closed
    assert closed['nativeOperationId']==operation and closed['admissionId']==admission
    emit({'step':'closed','number':number,'operationId':operation,'admissionId':admission,
          'state':closed['state']})


def archive_original(admission,namespace):
    reference={'directory':'sender-admissions','operationId':admission}
    plan=root_admin({'schema':1,'action':'journal-archive-plan','namespaceSha256':namespace,
                     'entries':[reference]})
    assert plan['state']=='ARCHIVE_PLAN' and plan['originalsRetained'] and not plan['credentialsChanged'],plan
    original=str(uuid4())
    request={'schema':1,'action':'journal-archive','namespaceSha256':namespace,'archiveId':original,
             'entries':[reference],'expectedEntriesSha256':plan['entriesSha256']}
    emit({'step':'begin-archive','request':request})
    result=root_admin(request)
    assert result['state']=='ARCHIVE_RECORDED' and result['archiveId']==original,result
    assert result['originalsRetained'] and not result['credentialsChanged'] and not result['startRequested']
    readback=root_admin({'schema':1,'action':'journal-archive-read','namespaceSha256':namespace,
                        'archiveId':original})
    assert readback==result
    emit({'step':'archive-original','receipt':readback})


action, expected_root, *args = sys.argv[1:]
identity=Path('/').stat()
assert os.geteuid()==0 and f'{identity.st_dev}:{identity.st_ino}'==expected_root
namespace=root_admin({'schema':1,'action':'gwt-sender-namespace'})['namespaceSha256']
if action=='fill':
    assert not args
    for number in range(1,258):
        simulate_available_request(number,namespace)
elif action=='archive':
    assert len(args)==1
    archive_original(args[0],namespace)
elif action=='read-archive':
    assert len(args)==1
    emit(root_admin({'schema':1,'action':'journal-archive-read','namespaceSha256':namespace,'archiveId':args[0]}))
else:
    raise ValueError(action)
