import json, os, socket, struct, subprocess, sys, time
identity = open('/srv/yofc-r400c/restore-id-main').read().strip()
payload = json.dumps(dict(schema=1, action='main-guarded-original', restoreId=identity)).encode()
state = lambda: subprocess.run(['systemctl', 'show', 'kura-recovery-main.socket', 'kura-recovery-main.service', '-p', 'Id', '-p', 'ActiveState', '-p', 'Result', '-p', 'ExecMainStatus', '-p', 'ExecMainStartTimestamp'], capture_output=True, text=True).stdout.replace('\n', ' ')
print('before:', state())
data, outcome = b'', 'eof'
with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
    connection.settimeout(30)
    connection.connect('/run/kura-recovery-main.sock')
    connection.sendall(struct.pack('!I', len(payload)) + payload)
    connection.shutdown(socket.SHUT_WR)
    try:
        while True:
            chunk = connection.recv(65536)
            if not chunk:
                break
            data += chunk
    except OSError as error:
        outcome = repr(error)
length, = struct.unpack('!I', data[:4]) if len(data) >= 4 else (0,)
print('peer uid', os.geteuid(), 'received', len(data), 'bytes; reply:', data[4:4 + length].decode(errors='replace') if length else None, '; how the connection ended:', outcome)
time.sleep(1)
print('after: ', state())
