#!/bin/bash
# java-ntp against a local static NTP server (+3 s); expect the typed clock broker to step the system clock.
set -uo pipefail
cd /srv/yofc-r346; phase=${1:-clock2}
systemctl mask --runtime --now systemd-timesyncd.service 2>&1 | tail -1 || true
systemd-run --unit=r346-ntp --collect -p User=root python3 /srv/yofc-r346/ntp-server.py 127.0.0.1 3 2>&1 | tail -1; sleep 1
echo "== root control (before the broker run): the kernel allows clock_settime in this VM"
python3 -c "
import ctypes,time
l=ctypes.CDLL(None,use_errno=True); t=time.time()+0.5
class TS(ctypes.Structure): _fields_=[('s',ctypes.c_long),('ns',ctypes.c_long)]
r=l.clock_settime(0,ctypes.byref(TS(int(t),int((t%1)*1e9)))); print('root clock_settime rc',r,'errno',ctypes.get_errno())"
sleep 3
python3 -B prepare-request.py clock-r346-cfg-get-before.json request-$phase.json
date -u +"before wall %FT%T.%N"; mono=$(cut -d' ' -f1 /proc/uptime); wall=$(date +%s.%N)
( for i in $(seq 1 60); do for pid in $(pgrep -x python3 -u kura-clock 2>/dev/null; pgrep -u kura-clock 2>/dev/null); do grep -E '^(Uid|CapInh|CapPrm|CapEff|CapBnd|CapAmb|NoNewPrivs|Groups)' /proc/$pid/status 2>/dev/null && echo "exe=$(readlink /proc/$pid/exe)"; done; sleep 0.25; done ) > broker-process-status-$phase.txt 2>&1 &
bash clock-session.sh "$phase" "request-$phase.json"
for i in $(seq 1 80); do grep -q "Clock update\|Clock sample" /var/log/kura.log 2>/dev/null && grep -qE "Offset: 3000|Clock sample" <(tail -200 /var/log/kura.log) && break; sleep 1; done; sleep 6
wall2=$(date +%s.%N); mono2=$(cut -d' ' -f1 /proc/uptime)
python3 - "$wall" "$wall2" "$mono" "$mono2" <<'PY'
import sys
w1,w2,m1,m2=map(float,sys.argv[1:5]); print(f"wall delta {w2-w1:.3f} monotonic delta {m2-m1:.3f} step={(w2-w1)-(m2-m1):.3f}")
PY
echo "== Kura log"; grep -nE "Clock update|Clock sample|ClockPrivilege|clock" /var/log/kura.log | tail -6 | cut -c1-240
echo "== broker unit result"; systemctl show kura-clock-broker.service -p Result -p ExecMainStatus -p ActiveState -p SubState | paste -sd' '
journalctl -b --no-pager -u kura-clock-broker.service | tail -8 | cut -c1-240
echo "== broker records"; d=$(dirname "$(find /var/lib /run -name admission.lock -user kura-clock 2>/dev/null | head -1)"); echo "dir=$d"; ls -la "$d"
for f in intent.json prepared-context.json commit-intent.json result.json; do test -e "$d/$f" && { printf '%s ' "$f"; cat "$d/$f"; echo; }; done
echo "== process status (captured while the broker ran)"; sort -u broker-process-status-$phase.txt | head -14
echo "== wall after"
timedatectl | grep -E "synchronized|NTP service"
