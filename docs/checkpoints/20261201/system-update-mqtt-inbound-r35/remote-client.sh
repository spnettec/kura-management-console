#!/bin/sh
set -eu
operation=$1
phase=$2
case "$phase" in missing|download) action=download;; install) action=install;; *) exit 41;; esac
id=$(cat /r35/requests/"$phase.request-id")
pin=$(cat /r35/requester.pin)
case "$operation" in
  subscribe)
    printf '%s\n' "$$" > "/r35/$phase.subscriber-pid"
    set -- mosquitto_sub -i "r35-sub-$phase-$id" -W 100 \
      -t "EDC/r35-account/r35-requester/DEPLOY-V2/REPLY/$id" \
      -t "EDC/r35-account/r35-requester/DEPLOY-V2/NOTIFY/r35-gateway/$action" \
      -F "$(printf '%%t\t%%p')"
    ;;
  publish)
    set -- mosquitto_pub -i "r35-pub-$phase" -q 1 \
      -t "EDC/r35-account/r35-gateway/DEPLOY-V2/EXEC/$action" \
      -f "/r35/requests/$phase.json"
    ;;
  *) exit 42;;
esac
exec "$@" -h r35-broker -p 8883 --cafile /r35/ca.crt -u r35-requester -P "$pin"
