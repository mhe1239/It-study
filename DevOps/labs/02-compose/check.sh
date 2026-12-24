#!/usr/bin/env bash
# 전체 경로(Nginx → 앱 → DB)를 확인한다. 메모 한 건이 추가된다.
url=http://localhost:8080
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
exit $fail
