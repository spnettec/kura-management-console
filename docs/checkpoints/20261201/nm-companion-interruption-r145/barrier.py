from pathlib import Path
import socket,time
assert socket.gethostname()=='yofc-nm-removal-r145'
p=Path('/run/r145')
(p/'at-stop').touch(exist_ok=False)
for _ in range(500):
    if (p/'release').exists():break
    time.sleep(.05)
else:raise RuntimeError('R145 stop barrier expired')
