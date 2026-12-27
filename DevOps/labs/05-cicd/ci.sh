#!/usr/bin/env bash
# 앱 이미지를 빌드해 저장소에 올린다. 사용법: bash ci.sh <태그>
set -euo pipefail
cd "$(dirname "$0")"

tag=${1:-}
if [ -z "$tag" ]; then
    echo "사용법: bash ci.sh <태그>" >&2
    exit 1
fi

REGISTRY=${REGISTRY:-localhost:5005}
image="$REGISTRY/notes-api:$tag"

echo "1/3 테스트"
# 테스트가 실패하면 set -e로 여기서 멈춘다. 아무것도 빌드하거나 올리지 않는다
docker run --rm -v "$PWD":/src:ro -w /src python:3.12-slim sh -c "pip install -q --root-user-action=ignore -r requirements.txt && python -m unittest -v"

echo "2/3 빌드"
docker build --build-arg APP_VERSION="$tag" -t "$image" .

echo "3/3 푸시"
docker push "$image"

echo "푸시 완료: $image"
