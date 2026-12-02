"""Install the narrow acceptance bundle through this fixture's local OSGi console."""
from pathlib import Path
import re
import socket
import sys
import time

fixture = Path('/opt/eclipse/kura/data/r124-acceptance')
mode = sys.argv[1]
assert mode in ('install', 'uninstall')

pending = bytearray()


def telnet_data(conn, chunk):
    pending.extend(chunk)
    payload = bytearray()
    consumed = 0
    while consumed < len(pending):
        if pending[consumed] != 255:
            payload.append(pending[consumed])
            consumed += 1
            continue
        if len(pending) - consumed < 2:
            break
        operation = pending[consumed + 1]
        if operation in (251, 252, 253, 254):
            if len(pending) - consumed < 3:
                break
            option = pending[consumed + 2]
            if operation == 251:
                conn.sendall(bytes((255, 253 if option in (1, 3) else 254, option)))
            if operation == 253:
                conn.sendall(bytes((255, 251 if option in (24, 31) else 252, option)))
                if option == 31:
                    conn.sendall(bytes((255, 250, 31, 0, 100, 0, 40, 255, 240)))
            consumed += 3
        elif operation == 250:
            end = pending.find(bytes((255, 240)), consumed + 2)
            if end < 0:
                break
            if pending[consumed + 2:end] == bytes((24, 1)):
                conn.sendall(bytes((255, 250, 24, 0)) + b'VT100' + bytes((255, 240)))
            consumed = end + 2
        else:
            if operation == 255:
                payload.append(255)
            consumed += 2
    del pending[:consumed]
    return payload


def response(conn):
    end = time.monotonic() + 9
    data = bytearray()
    while time.monotonic() < end:
        try:
            chunk = conn.recv(65536)
        except TimeoutError:
            if re.search(rb'(?:osgi>|g! )[ \r\n]*$', data):
                break
            continue
        if not chunk:
            break
        data.extend(telnet_data(conn, chunk))
        if re.search(rb'(?:osgi>|g! )[ \r\n]*$', data):
            break
    return data.decode(errors='replace')

with socket.create_connection(('127.0.0.1', 5002), timeout=5) as conn:
    conn.settimeout(0.5)
    greeting = response(conn)
    assert re.search(r'(?:osgi>|g! )', greeting), repr(greeting)
    if mode == 'install':
        assert not Path('role-bundle.id').exists()
        conn.sendall(f'install {fixture.joinpath("nat-fixture.jar").as_uri()}\r\n'.encode())
        installed = response(conn)
        result = re.search(r'(?:Bundle id is|Bundle ID:)\s*(\d+)', installed)
        assert result, repr(installed)
        identity = int(result.group(1))
        assert identity > 0
        Path('role-bundle.id').write_text(f'{identity}\n')
        conn.sendall(f'start {identity}\r\n'.encode())
        started = response(conn)
        assert 'Exception' not in started and 'Error' not in started, repr(started)
        print('Temporary fixture bundle started', identity, flush=True)
    else:
        identity = int(Path('role-bundle.id').read_text())
        conn.sendall(f'uninstall {identity}\r\n'.encode())
        removed = response(conn)
        assert 'Exception' not in removed and 'Error' not in removed, repr(removed)
        print('Temporary fixture bundle uninstalled', identity, flush=True)
