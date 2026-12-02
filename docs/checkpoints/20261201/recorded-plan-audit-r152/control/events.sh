#!/bin/bash
set -euo pipefail
b=$(cd "$(dirname "$0")/.." && pwd)
exec bash "$b/control/run.sh" "$1" -f "${R152_SOURCE:-$b/source/kura}/kura-osgi-tests/pom.xml" -Posgi-it "-Dlog4j2.configurationFile=$b/control/log4j2.xml" "-Djava.io.tmpdir=$b/evidence/temp" -Djunit.jupiter.tempdir.cleanup.mode.default=NEVER '-Dtest=ConfigurationServiceRuntimeIT#publishesSessionChangeOnlyForCommittedPlan' '-Dit.test=ConfigurationServiceRuntimeIT#publishesSessionChangeOnlyForCommittedPlan' verify
