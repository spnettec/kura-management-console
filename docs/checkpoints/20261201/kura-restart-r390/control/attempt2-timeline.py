#!/usr/bin/env python3
# R390: reads a Kura log and lists every Equinox container start with the time, whether graceful "Framework stop" lines
# precede it, and the last line logged before it. Applied to the kura.log of R380's second attempt (kept with the R380
# checkpoint) and to this round's own logs, it shows that a cold boot of the container leaves no stop lines either.
import re, sys
for path in sys.argv[1:]:
    lines = open(path, encoding='utf-8', errors='replace').read().split('\n')
    print('==', path)
    prev, starts = None, []
    for n, l in enumerate(lines, 1):
        m = re.search(r'Equinox Container: ([0-9a-f-]{36})', l)
        if m and m.group(1) != prev:
            starts.append(n); prev = m.group(1)
    for i, n in enumerate(starts):
        lo = starts[i - 1] if i else 1
        stop = sum(1 for k in range(lo, n) if 'Framework stop' in lines[k - 1])
        last = [k for k in range(lo, n) if lines[k - 1].strip()]
        print('%s  container %d  graceful-stop-lines-before: %d  %s' % (lines[n - 1][:23], i + 1, stop,
              ('| last line before: ' + lines[last[-1] - 1][:120]) if last else ''))
