#!/bin/bash
# R390 guest: Kura's unit identity and the memory counters of its cgroup (read-only).
echo "time $(date '+%H:%M:%S.%N')"
systemctl show -p MainPID -p InvocationID -p NRestarts -p ExecMainStatus -p ExecMainCode -p Result -p ActiveEnterTimestamp kura | paste -sd' '
cg=/sys/fs/cgroup"$(systemctl show --value -p ControlGroup kura)"
for f in memory.current memory.peak memory.max memory.events; do printf '%s: ' "$f"; paste -sd' ' < "$cg/$f" 2>/dev/null || echo n/a; done
echo "container memory.events: $(paste -sd' ' < /sys/fs/cgroup/memory.events 2>/dev/null || echo n/a)"
echo "hs_err or heap dump files: $(ls /opt/eclipse/kura/hs_err_pid*.log /opt/eclipse/kura/user/hs_err_pid*.log /opt/eclipse/kura/*.hprof /var/log/kura/hs_err_pid*.log 2>/dev/null | wc -l)"
echo "container: memory.current $(cat /sys/fs/cgroup/memory.current 2>/dev/null) memory.peak $(cat /sys/fs/cgroup/memory.peak 2>/dev/null) memory.max $(cat /sys/fs/cgroup/memory.max 2>/dev/null)"
echo "kura.log lines: $(wc -l < /var/log/kura.log); Equinox container ids in kura.log: $(grep -o 'Equinox Container: [0-9a-f-]*' /var/log/kura.log | sort -u | wc -l)"
