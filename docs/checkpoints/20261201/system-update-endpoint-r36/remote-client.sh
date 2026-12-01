#!/bin/sh
set -eu
operation=$1
phase=$2
case "$phase" in missing|download) action=download;; install) action=install;; *) exit 41;; esac
id=$(cat /r36/requests/"$phase.request-id")
pin=$(cat /r36/requester.pin)
case "$operation" in
  subscribe)
    printf '%s\n' "$$" > "/r36/$phase.subscriber-pid"
    set -- mosquitto_sub -i "r36-sub-$phase-$id" -W 100 \
      -t "EDC/r36-account/r36-requester/DEPLOY-V2/REPLY/$id" \
      -t "EDC/r36-account/r36-requester/DEPLOY-V2/NOTIFY/r36-gateway/$action" \
      -F "$(printf '%%t\t%%p')"
    ;;
  publish)
    set -- mosquitto_pub -i "r36-pub-$phase" -q 1 \
      -t "EDC/r36-account/r36-gateway/DEPLOY-V2/EXEC/$action" \
      -f "/r36/requests/$phase.json"
    ;;
  *) exit 42;;
esac
exec "$@" -h r36-broker -p 8883 --cafile /r36/ca.crt -u r36-requester -P "$pin"
