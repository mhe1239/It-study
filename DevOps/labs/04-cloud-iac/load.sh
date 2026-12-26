#!/usr/bin/env bash
# 요청을 계속 보내고 상태 코드와 응답한 서버를 센다. 사용법: bash load.sh [초] [경로]
url=${URL:-$(terraform output -raw url)} || exit 1
seconds=${1:-15}
path=${2:-/notes}
end=$((SECONDS + seconds))

while [ $SECONDS -lt $end ]; do
    curl -s -o /dev/null -m 10 -w '%{http_code} %header{x-instance} %{time_total}\n' "$url$path"
    sleep 0.2
done | awk '
    { total++; code[$1]++; if (NF == 3) app[$2]++; if ($NF > max) max = $NF }
    END {
        printf "요청 %d건, 가장 느린 응답 %.2f초\n", total, max
        for (c in code) printf "  상태 %s: %d건\n", c, code[c]
        for (a in app) printf "  서버 %s: %d건\n", a, app[a]
    }'
