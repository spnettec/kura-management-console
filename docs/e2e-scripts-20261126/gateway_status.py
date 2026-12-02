"""Validate the four expected gateway identities in e2e-api.py list output."""
from pathlib import Path
import sys

GATEWAYS = tuple(f"yofc-gw-{number}" for number in range(1, 5))


def online_gateways(lines):
    observations = {gateway: [] for gateway in GATEWAYS}
    for line in lines:
        fields = line.split()
        if fields and fields[0] in observations:
            observations[fields[0]].append(fields[1:3] == ["online=True", "kuraAvailable=True"])
    return {gateway for gateway, statuses in observations.items() if statuses == [True]}


if __name__ == "__main__":
    healthy = online_gateways(Path(sys.argv[1]).read_text().splitlines())
    for gateway in GATEWAYS:
        print(gateway, "online + kuraAvailable" if gateway in healthy else "缺少唯一的在线且可用记录")
    sys.exit(0 if len(healthy) == len(GATEWAYS) else 1)
