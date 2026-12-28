#!/usr/bin/env bash
# Argo CD 동기화 상태와 Gateway → 앱 → DB 경로를 확인한다. 메모 한 건이 추가된다.
url=http://localhost:8086
fail=0

state=$(kubectl -n argocd get application notes -o jsonpath='{.status.sync.status} {.status.health.status}' 2>/dev/null)
if [ "$state" = "Synced Healthy" ]; then echo "OK   Argo CD 동기화 ($state)"; else echo "FAIL Argo CD 동기화: '$state'"; fail=1; fi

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

exit $fail
