set -euo pipefail
chmod 0755 /srv/yofc-r206/workload.sh /srv/yofc-r206/http-handler.sh
docker image inspect yofc-r206-workload:1 --format '{{.Id}} {{json .Config.Entrypoint}}'
stage=$(docker create --name r206-image-staging-v2 --label org.yofc.kura.fixture=r206-image-staging-v2 sha256:abbc135a7d3909a5eb6a56aac4c769cf15be025e3c9e226b8660f2b2b378158b)
test "$(docker inspect -f '{{.State.Status}} {{.HostConfig.Privileged}} {{json .Mounts}}' "$stage")" = 'created false []'
docker cp /srv/yofc-r206/workload.sh "$stage:/usr/local/bin/r206-workload.sh"
docker cp /srv/yofc-r206/http-handler.sh "$stage:/usr/local/bin/r206-http-handler.sh"
docker commit --change 'ENTRYPOINT ["/usr/local/bin/r206-workload.sh"]' --change 'CMD []' --change 'LABEL org.yofc.kura.fixture=r206-workload-image-v2' "$stage" yofc-r206-workload:2
docker rm "$stage"
docker image inspect yofc-r206-workload:2 --format '{{.Id}} {{.Architecture}} {{json .Config.Entrypoint}}'
test -z "$(docker ps -aq)"
