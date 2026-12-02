from pathlib import Path
import socket,time
assert socket.gethostname()=='yofc-nm-removal-r146'
p=Path('/run/r146')
(p/'at-stop').touch(exist_ok=False)
for _ in range(500):
    if (p/'release').exists():break
    time.sleep(.05)
else:raise RuntimeError('R146 stop barrier expired')
