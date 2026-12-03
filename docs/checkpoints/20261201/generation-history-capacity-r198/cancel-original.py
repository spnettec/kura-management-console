import json
import socket
import sys
from pathlib import Path
from uuid import uuid4

sys.path.insert(0,'/opt/eclipse/kura/bin')
from kura_key_service import SOCKET, decode, peer, read_frame, send_frame


def root_client(request):
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as connection:
        connection.settimeout(25)
        connection.connect(SOCKET)
        assert peer(connection)[1] == 0
        send_frame(connection,request)
        connection.shutdown(socket.SHUT_WR)
        reply = decode(read_frame(connection))
        assert connection.recv(1) == b''
        return reply


root = Path('/').stat()
assert f'{root.st_dev}:{root.st_ino}' == sys.argv[1]
preparation = sys.argv[2]
proof = root_client({'schema':1,'action':'generation-preparation-read','preparationId':preparation})
assert proof['state'] == 'RECORDED' and proof['preparationId'] == preparation
namespace = root_client({'schema':1,'action':'gwt-sender-namespace'})['namespaceSha256']
request = {'schema':1,'action':'generation-cancel','operationId':str(uuid4()),'preparationId':preparation,
           'expectedHistorySha256':proof['historySha256'],'expectedRingSha256':proof['generation']['ringSha256']}
envelope = {'schema':1,'action':'sender-reserve','admissionId':str(uuid4()),'source':'local-admin',
            'namespaceSha256':namespace,'request':request}
# Preserve the original identifiers before Root receives either write.
print(json.dumps({'dispatch':envelope['admissionId'],'request':request}),flush=True)
reservation = root_client(envelope)
assert reservation['state'] == 'RESERVED' and reservation['newlyReserved'], reservation
result = root_client(dict(envelope,action='sender-command'))
assert result['state'] == 'SUCCEEDED' and result['operationId'] == request['operationId'], result
assert result['preparationId'] == preparation and result['historyRetained'] and not result['credentialsChanged']
print(json.dumps({'reservation':reservation,'result':result}),flush=True)
