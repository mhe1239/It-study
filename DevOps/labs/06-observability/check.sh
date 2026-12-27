#!/usr/bin/env bash
# 전체 경로(LB → 앱 → DB)와 분산 여부를 확인한다. 메모 한 건이 추가된다.
url=http://localhost:8084
fail=0

expect() { # 이름, 기대 상태 코드, curl 인자...
    local name=$1 want=$2 got
    shift 2
    got=$(curl -s -o /dev/null -m 5 -w '%{http_code}' "$@")
    if [ "$got" = "$want" ]; then echo "OK   $name ($got)"; else echo "FAIL $name: 기대 $want, 실제 $got"; fail=1; fi
}

expect "헬스체크"        200 "$url/health"
expect "메모 저장"       201 -d '{"body":"check"}' "$url/notes"
expect "메모 조회"       200 "$url/notes"
expect "잘못된 입력 거부" 400 -d 'not json' "$url/notes"
expect "없는 경로"       404 "$url/nope"

apps=$(for _ in $(seq 30); do curl -s -m 5 -o /dev/null -w '%header{x-instance}\n' "$url/live"; done | sort -u | grep -c .)
if [ "$apps" -ge 2 ]; then echo "OK   분산 (앱 ${apps}대가 응답)"; else echo "FAIL 분산: 앱 ${apps}대만 응답"; fail=1; fi

if curl -s -m 5 localhost:9090/api/v1/query --data-urlencode 'query=count(up{job="api"}==1)' | grep -q '"3"\]'; then
    echo "OK   Prometheus가 앱 3대를 수집"
else
    echo "FAIL Prometheus가 앱 3대를 수집하지 못함"; fail=1
fi

if curl -s -m 5 -G localhost:3100/loki/api/v1/query --data-urlencode 'query=sum(count_over_time({service="lb"}[5m]))' | grep -q '"result":\[{'; then
    echo "OK   Loki에 LB 로그"
else
    echo "FAIL Loki에 LB 로그 없음"; fail=1
fi

got=$(curl -s -o /dev/null -m 5 -w '%{http_code}' http://localhost:3000/api/health)
if [ "$got" = 200 ]; then echo "OK   Grafana 헬스체크 ($got)"; else echo "FAIL Grafana 헬스체크: 기대 200, 실제 $got"; fail=1; fi

exit $fail
