#!/usr/bin/env bash
# 이미지를 빌드해 kind 클러스터에 넣는다
set -euo pipefail

if [ $# -lt 1 ]; then
    echo "태그가 없다. 사용법: bash build.sh <태그>" >&2
    exit 1
fi

tag=$1
cluster=${KIND_CLUSTER:-gitops}
cd "$(dirname "$0")"

docker build --build-arg APP_VERSION="$tag" -t "notes-api:$tag" .
kind load docker-image "notes-api:$tag" --name "$cluster"
