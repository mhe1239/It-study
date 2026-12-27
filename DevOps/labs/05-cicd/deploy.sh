#!/usr/bin/env bash
# 저장소에서 새 이미지를 받아 한 대씩 교체하고, 확인에 실패하면 옛 버전으로 되돌린다.
# 사용법: bash deploy.sh <태그>
set -euo pipefail
cd "$(dirname "$0")"

tag=${1:-}
if [ -z "$tag" ]; then
    echo "사용법: bash deploy.sh <태그>" >&2
    exit 1
fi
export TAG=$tag

# 받을 이미지가 없으면 여기서 멈춘다. 실행 중인 앱은 바뀌지 않는다
docker compose pull api

old=$(docker compose ps -q api)
if [ -z "$old" ]; then
    # 첫 배포: 옛 버전이 없으니 바로 올리고 확인만 한다
    docker compose up -d --wait
    if ! bash check.sh; then
        echo "확인 실패: 첫 배포라 되돌릴 버전이 없습니다"
        exit 1
    fi
    echo "배포 완료: $TAG"
    exit 0
fi

prev=$(docker inspect -f '{{.Config.Image}}' "$(head -n 1 <<< "$old")")
prev=${prev##*:}
echo "현재 버전 $prev -> 새 버전 $TAG"

count=$(wc -w <<< "$old")
echo "새 앱 ${count}대 추가"
# 새 앱이 healthy가 되지 못하면 여기서 멈춘다. 옛 앱은 그대로 남는다
if ! docker compose up -d --wait --no-deps --no-recreate --scale api=$((count * 2)) api; then
    # 방금 만든 새 앱만 치운다. 옛 앱은 건드리지 않는다
    for id in $(docker compose ps -a -q api); do
        grep -qx "$id" <<< "$old" || docker rm -f "$id" > /dev/null
    done
    echo "새 버전이 준비되지 않아 배포를 멈췄습니다. 옛 버전 $prev 유지"
    exit 1
fi
sleep 3 # LB가 새 앱을 목록에 넣을 시간

for id in $old; do
    echo "옛 앱 ${id:0:12} 제거"
    docker stop "$id" > /dev/null
    docker rm "$id" > /dev/null
    sleep 3
done

if ! bash check.sh; then
    if [ -n "${prev:-}" ] && [ -z "${NO_ROLLBACK:-}" ]; then
        echo "확인 실패: $prev(으)로 되돌립니다"
        NO_ROLLBACK=1 bash deploy.sh "$prev"
        exit 1
    fi
    exit 1
fi

echo "배포 완료: $TAG"
