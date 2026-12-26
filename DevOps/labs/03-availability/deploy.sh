#!/usr/bin/env bash
# 새 앱을 먼저 띄우고, 준비되면 옛 앱을 한 대씩 내린다.
set -euo pipefail
cd "$(dirname "$0")"

old=$(docker compose ps -q api)
count=$(wc -w <<< "$old")
[ "$count" -gt 0 ] || { echo "실행 중인 앱이 없습니다. docker compose up -d --build --wait를 먼저 실행하세요."; exit 1; }

docker compose build api
echo "새 앱 ${count}대 추가"
# 새 앱이 healthy가 되지 못하면 여기서 멈춘다. 옛 앱은 그대로 남는다
docker compose up -d --wait --no-deps --no-recreate --scale api=$((count * 2)) api
sleep 3 # LB가 새 앱을 목록에 넣을 시간

for id in $old; do
    echo "옛 앱 ${id:0:12} 제거"
    docker stop "$id" > /dev/null
    docker rm "$id" > /dev/null
    sleep 3
done
echo "배포 완료"
