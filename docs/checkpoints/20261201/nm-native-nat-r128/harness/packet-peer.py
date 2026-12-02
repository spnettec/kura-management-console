"""One bounded, synthetic UDP exchange inside an owned namespace."""
import json
import socket
import sys

target = '198.18.128.8'
port = 48728
mode, label = sys.argv[1:]
payload = f'yofc-r128-udp-{label}'.encode()
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as channel:
    if mode == 'server':
        channel.bind((target, port))
        channel.settimeout(10)
        print('ready', flush=True)
        data, address = channel.recvfrom(128)
        assert data == payload
        channel.sendto(b'echo:' + data, address)
        print(json.dumps({'peerIp': address[0], 'peerPort': address[1], 'token': data.decode()}), flush=True)
    else:
        assert mode == 'client'
        channel.settimeout(4)
        channel.bind(('192.0.2.20', 0))
        tx_port = channel.getsockname()[1]
        channel.sendto(payload, (target, port))
        data, address = channel.recvfrom(128)
        assert data == b'echo:' + payload and address == (target, port), address
        print(json.dumps({'localIp': channel.getsockname()[0], 'localPort': tx_port,
                          'remoteIp': address[0], 'remotePort': address[1], 'token': payload.decode()}), flush=True)
