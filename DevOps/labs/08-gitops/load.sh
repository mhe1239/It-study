#!/usr/bin/env bash
# 요청을 계속 보내고 상태 코드와 응답한 버전을 센다. 사용법: bash load.sh [초] [경로]
seconds=${1:-15}
path=${2:-/notes}
end=$((SECONDS + seconds))

while [ $SECONDS -lt $end ]; do
    curl -s -o /dev/null -m 10 -w '%{http_code} %header{x-version} %{time_total}\n' "http://localhost:8086$path"
    sleep 0.05
done | awk '
    { total++; code[$1]++; if (NF == 3) ver[$2]++; if ($NF > max) max = $NF }
    END {
        printf "요청 %d건, 가장 느린 응답 %.2f초\n", total, max
        for (c in code) printf "  상태 %s: %d건\n", c, code[c]
        for (v in ver) printf "  버전 %s: %d건\n", v, ver[v]
    }'
