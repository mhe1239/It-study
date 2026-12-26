# 3단계 실습: 확장·가용성

앱을 3대로 늘리고 앞에 로드 밸런서(LB)를 둔다. 하나씩 꺼 보면서 무엇이 버티고 무엇이 무너지는지 확인한다. ([전체 로드맵](../../docs/infra-roadmap.md) · [2단계](../02-compose/README.md))

```text
                              ┌──▶ api 1 ──┐
클라이언트 ──:8082──▶ lb(Nginx) ──▶ api 2 ──┼──▶ db(PostgreSQL) ──▶ 볼륨 db-data
                              └──▶ api 3 ──┘──▶ cache(Redis)
                    └──── front ────┘└──────── back ────────┘
```

**완료 기준**

- [ ] `bash check.sh`가 모두 `OK`
- [ ] 요청을 계속 보내는 중에 앱 1대를 꺼도 모두 `200`
- [ ] 방문 수가 앱마다 다른 이유를 설명하고 Redis로 해결
- [ ] 조회 실패 없이 새 버전 배포
- [ ] 남은 단일 장애점(SPOF)을 표시한 구성도, ADR, 장애 실험 기록 작성

**2단계와 달라지는 것**

| | 2단계 | 3단계 |
|---|---|---|
| 앱 | 1대 | 3대 (`replicas: 3`) |
| Nginx의 역할 | 요청 전달 | 요청 분산, 실패한 앱 제외, 재시도 |
| 헬스체크 | DB만 | 앱에도 추가 |
| 공유해야 할 상태 | 앱이 하나라 문제가 드러나지 않음 | 앱 밖(DB, Redis)에 둔다 |

## 1. 준비

Docker Desktop을 켜고 Ubuntu 터미널에서 실행한다. WSL 연동은 [2단계 1번](../02-compose/README.md#1-준비)과 같다.

```bash
cd /mnt/c/Creator/It-study/It-study/DevOps/labs/03-availability
cp .env.example .env
nano .env                # DB_PASSWORD를 바꾼다. VISITS_STORE는 아직 그대로 둔다
```

8082 포트와 별도의 볼륨을 쓰므로 1, 2단계 서비스는 켜 두어도 된다.

## 2. 파일 읽기

실행 전에 답을 찾아본다.

- [compose.yaml](compose.yaml): 앱은 몇 대인가? 앱 헬스체크는 왜 `/health`가 아니라 `/live`를 부르는가?
- [nginx.conf](nginx.conf): 앱이 3대인데 `server` 줄은 왜 하나인가? 어떤 요청은 재시도하지 않는가? `@retry`는 언제 쓰이는가?
- [app.py](app.py): 앱을 여러 대 띄웠을 때 문제가 될 변수는 무엇인가?

## 3. 실행과 분산 확인

```bash
docker compose up -d --build --wait
docker compose ps        # api가 3개
bash check.sh
bash load.sh 5           # 5초 동안 요청을 보내고 결과를 센다
```

`load.sh`의 "앱" 줄은 응답한 컨테이너의 ID다. 요청이 세 앱에 비슷하게 나뉘어야 한다.

앱 수를 바꾸는 것도 명령 하나다.

```bash
docker compose up -d --wait --scale api=5
sleep 3 && bash load.sh 5    # LB 설정을 고치지 않았는데 5대로 나뉜다
docker compose up -d --wait --scale api=3
```

생각할 것: 앱이 5대가 되면 처리량도 5배가 될까? 모든 앱이 같은 DB를 쓴다.

## 4. 상태를 앱 안에 두면

`/visits`는 부를 때마다 방문 수를 1씩 올린다. 6번 부르면 어떤 숫자가 나올지 먼저 예상한다.

```bash
for i in {1..6}; do curl -s http://localhost:8082/visits; echo; done
```

숫자가 1씩 늘지 않는다. 앱마다 자기 메모리에 따로 세기 때문이다. 로그인 정보를 이렇게 저장했다면 요청마다 로그인이 풀렸다 돌아왔다 할 것이다.

`.env`에서 `VISITS_STORE=redis`로 바꾸고 다시 해 본다.

```bash
docker compose up -d --wait && sleep 3
for i in {1..6}; do curl -s http://localhost:8082/visits; echo; done
```

어느 앱이 응답해도 숫자가 이어진다. 이렇게 앱이 자기 안에 상태를 두지 않는 것을 **stateless**라고 한다. 그래야 앱을 마음대로 늘리고, 끄고, 바꿀 수 있다. 메모는 처음부터 DB에 있었으므로 문제가 없었다.

## 5. 장애 실험

실행 전에 "예상" 칸을 먼저 채운다.

| 실험 | 명령 | 예상 | 실제 |
|---|---|---|---|
| A. 앱 1대 중지 | `docker stop notes-ha-api-1` | | |
| B. 앱 1대 멈춤(응답 없음) | `docker pause notes-ha-api-1` | | |
| C. Redis 중지 | `docker compose stop cache` | | |
| D. DB 중지 | `docker compose stop db` | | |
| E. LB 중지 | `docker compose stop lb` | | |

터미널 두 개를 쓴다. 첫 터미널에서 요청을 보내는 동안 둘째 터미널에서 실험 명령을 실행한다.

```bash
bash load.sh 15              # 첫 터미널
```

```bash
docker compose ps -a         # 둘째 터미널: 실험 명령 실행 후 상태 확인
```

B에서는 멈춘 상태에서 저장 요청도 보내 본다.

```bash
sleep 10; for i in {1..6}; do curl -s -o /dev/null -w '%{http_code} %{time_total}초\n' -d '{"body":"B 실험"}' http://localhost:8082/notes; done
```

C에서는 `/visits`와 `/notes`를 각각 확인한다.

```bash
curl -i http://localhost:8082/visits
curl -i http://localhost:8082/notes
```

실험마다 복구한 뒤 다음으로 넘어간다.

```bash
docker unpause notes-ha-api-1 && sleep 5    # B만
docker compose up -d --wait && sleep 3      # 나머지
```

<details>
<summary>결과 (실험 후에 펼치기)</summary>

- **A:** 모두 200. 가장 느린 응답만 약 1초다. LB가 꺼진 앱에 연결을 시도하다 1초(`proxy_connect_timeout`) 만에 포기하고 다른 앱으로 보낸다. 2단계 B에서는 계속 502였다.
- **B:** 조회는 모두 200이지만 가장 느린 응답이 약 3초(`proxy_read_timeout`)다. 저장은 **일부가 504**일 수 있다. 앱이 저장을 마쳤는지 LB가 알 수 없어, 두 번 저장될 위험이 있는 POST는 재시도하지 않는다. 완전히 죽은 앱보다 응답 없는 앱이 더 까다롭다.
- **C:** `/visits`만 몇 초 걸려 503이고 `/notes`는 200이다. 일부 기능만 잃는다. Redis를 다시 켜면 방문 수는 1부터 시작한다. 디스크에 저장하지 않도록 설정했기 때문이다.
- **D:** 앱 3대가 모두 `healthy`인데 `/notes`는 실패한다. 503이나 504가 몇 초씩 걸려 나온다. 앱을 늘려도 DB 장애는 막지 못한다.
- **E:** 상태 000, 즉 응답 자체가 없다. 앱 3대가 멀쩡해도 들어갈 문이 없다.

하나만 꺼져도 전체가 멈추는 부분이 **단일 장애점(SPOF)**이다. 여기서는 DB와 LB다. 그리고 모든 컨테이너가 PC 한 대에 있으므로 이 PC도 SPOF다.

</details>

## 6. 헬스체크 두 가지

| 경로 | 질문 | DB가 꺼지면 |
|---|---|---|
| `/live` | 이 앱의 프로세스가 응답하는가? | 200 |
| `/health` | 이 앱이 DB까지 써서 일할 수 있는가? | 503 |

앱을 교체할지 판단하는 데 `/health`를 쓰면 DB가 잠깐 끊겼을 때 멀쩡한 앱까지 모두 교체 대상이 된다. 앱을 다시 켜도 DB는 살아나지 않는다.

착각하기 쉬운 점이 두 가지 있다.

- Docker Compose는 `unhealthy`인 컨테이너를 표시만 하고 다시 시작하지 않는다. `restart`는 프로세스가 **종료됐을 때만** 동작한다.
- 이 LB는 Docker의 헬스체크 결과를 보지 않는다. 실제 요청이 실패한 횟수(`max_fails`)로 앱을 제외한다. 그래서 첫 몇 요청은 느려진다.

## 7. 끊김 없는 배포

먼저 2단계 방식으로 배포한다. `app.py`에서 `{"status": "ok"}`를 `{"status": "ok", "version": 2}`로 바꾼다.

```bash
bash load.sh 20                         # 첫 터미널
docker compose up -d --build --wait     # 둘째 터미널
```

앱이 3대인데도 502가 나온다. Compose가 세 대를 거의 동시에 교체하기 때문이다. **여러 대를 두는 것과 순서대로 교체하는 것은 별개다.**

이번에는 `version`을 3으로 바꾸고 [deploy.sh](deploy.sh)를 쓴다. 새 앱을 먼저 띄우고, 준비되면 옛 앱을 한 대씩 내린다.

```bash
bash load.sh 40                         # 첫 터미널
bash deploy.sh                          # 둘째 터미널
curl http://localhost:8082/health       # version 3
```

모두 200이어야 한다. `load.sh`는 조회만 보낸다. 저장 요청은 앱이 꺼지는 순간에 실패할 수 있다(아래 "이번에 뺀 것"). 배포 도중에는 옛 버전과 새 버전이 함께 응답한다. 새 버전이 DB 테이블 구조를 바꾼다면 어떤 문제가 생길까?

**도전:** `app.py` 첫 줄에 `raise SystemExit(1)`을 넣고 `deploy.sh`를 실행한다. 배포는 실패하지만 서비스는 유지된다. 코드를 되돌리고 `docker compose up -d --build --wait --scale api=3`으로 정리한다.

확인 후 `app.py`를 원래대로 되돌리고 다시 배포한다. 배포 후에는 컨테이너 번호가 바뀐다. 5번을 다시 하려면 `docker compose down` 후 `up`으로 번호를 초기화한다.

## 8. 기록

이 폴더에 `notes.md`를 만들어 남긴다.

```markdown
## 구성도
(요청 흐름, 네트워크 2개, SPOF에 표시)

## ADR: 앱을 stateless로 만들고 3대로 늘린다
- 상황:
- 결정:
- 포기한 것:

## 장애 실험
(5번 표)

## 배포 비교
(한꺼번에 교체 / 순차 교체: 요청 수, 실패 수)

## 아직 남은 SPOF
```

마지막 항목의 힌트: DB를 2대로 늘리면 끝날까? 한쪽에만 저장된 메모는 어떻게 되고, 누가 주 DB를 정하는가? LB와 PC는 어떻게 두 개로 만들까? 이런 일을 서비스로 빌려 쓰는 것이 4단계(클라우드 + IaC)의 출발점이다.

## 막힐 때

| 증상 | 확인 |
|---|---|
| `port is already allocated` | `docker ps`에서 8082를 쓰는 컨테이너 |
| 502 | `docker compose ps -a`, `docker compose logs --tail 20 api lb` |
| 503 | `docker compose logs --tail 20 api`의 `DB error` 또는 `Redis error` |
| 복구 중 `dependency failed to start` | 멈춘 앱이 아직 `unhealthy`다. `docker unpause` 후 5초 기다렸다 다시 실행 |
| `/visits` 숫자가 계속 따로 셈 | `.env`의 `VISITS_STORE=redis`, 수정 후 `docker compose up -d --wait` |
| `No such container: notes-ha-api-1` | 배포로 번호가 바뀌었다. `docker compose ps`의 이름을 쓴다 |

## 정리

```bash
docker compose down                  # 메모는 볼륨에 남는다
docker compose down -v --rmi local   # 메모와 빌드한 이미지까지 삭제한다
```

## 이번에 뺀 것

- **DB 이중화:** 복제와 자동 전환은 그 자체로 큰 주제다. 여기서는 DB가 SPOF라는 사실을 확인하는 데서 멈춘다.
- **조회 결과 캐시:** Redis는 공유 상태를 두는 용도로만 썼다. 조회 결과를 캐시하면 언제 지울지도 정해야 하는데, 지금은 DB가 느리지 않아 얻는 것이 없다.
- **처리 중인 요청 마무리:** 앱은 종료 신호를 받으면 처리 중인 요청을 끊는다. 조회는 LB가 재시도하지만 저장은 실패할 수 있다. 운영 환경이라면 새 요청을 막고 남은 요청을 끝낸 뒤 종료해야 한다.
