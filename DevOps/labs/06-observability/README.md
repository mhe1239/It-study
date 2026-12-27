# 6단계 실습: 관측성

3단계에서 일부러 낸 장애를 다시 일으키고, `load.sh` 대신 지표·로그·경보로 무엇이 고장 났는지 찾는다. ([전체 로드맵](../../docs/infra-roadmap.md) · [3단계](../03-availability/README.md) · [5단계](../05-cicd/README.md))

```text
클라이언트 ──:8084──▶ lb ──▶ api ×3 ──▶ db
                      │        │ /metrics
              JSON 접근 로그     ▼
                      │   prometheus(:9090) ── alerts.yml ──▶ 경보 4개
   docker.sock ──▶ alloy        │
                      ▼        │
                 loki(:3100)   │
                      └──▶ grafana(:3000) ◀┘   대시보드 "메모 서비스"
```

**완료 기준**

- [ ] `check.sh`가 모두 `OK`
- [ ] Grafana 대시보드의 패널 7개에 값이 나온다
- [ ] 장애 실험 A~D에서 어떤 경보가 언제 켜지는지 예상하고 확인한다
- [ ] 대시보드만 보고 실험 D의 원인(DB 잠금)을 설명한다
- [ ] 구성도, ADR, 장애 실험 기록 작성

**3단계와 달라지는 것**

| | 3단계 | 6단계 |
|---|---|---|
| 장애를 안 방법 | `load.sh`를 켜 둔 터미널 | 대시보드와 경보 |
| 앱이 남기는 것 | 접근 로그 | 접근 로그 + `/metrics`(요청 수, 처리 시간) |
| LB 로그 | 텍스트, `docker logs`로 본다 | JSON, Loki에서 상태 코드별로 센다 |
| 기록 기간 | 내가 보고 있을 때만 | Prometheus·Loki가 저장한다(이번 설정은 볼륨 없음) |
| 알려 주는 것 | 없음 | 경보 규칙 4개 |

## 1. 준비

Docker Desktop을 켜고 Ubuntu 터미널에서 실행한다. WSL 연동은 [2단계 1번](../02-compose/README.md#1-준비)과 같다.

```bash
cd /mnt/c/vscode/Creator/It-study/DevOps/labs/06-observability
cp .env.example .env
nano .env                # DB_PASSWORD, GRAFANA_PASSWORD를 바꾼다
```

8084, 9090, 3100, 3000 포트와 별도의 볼륨을 쓰므로 1~5단계 서비스는 켜 두어도 된다. 이미지를 처음 받으면 1GB 남짓 내려받는다.

## 2. 파일 읽기

실행 전에 답을 찾아본다.

- [app.py](app.py): 5단계와 무엇이 다른가? `PATHS`가 없으면 `/아무거나`로 요청할 때마다 무엇이 늘어나는가? `/metrics` 요청은 왜 세지 않는가?
- [prometheus.yml](prometheus.yml): 앱 IP를 적지 않았다. 앱 3대를 어떻게 찾는가?
- [alerts.yml](alerts.yml): `ApiInstanceDown`과 `ApiInstanceMissing`은 각각 어떤 장애에서 켜지는가? `for`는 왜 두는가?
- [nginx.conf](nginx.conf): 접근 로그를 왜 JSON으로 남기는가?
- [config.alloy](config.alloy), [compose.yaml](compose.yaml)의 alloy: 로그를 어디서 읽는가? 다른 Compose 프로젝트의 로그는 왜 들어오지 않는가?
- [grafana/dashboards/notes.json](grafana/dashboards/notes.json): 어느 패널이 Prometheus(앱이 센 것)이고 어느 패널이 Loki(LB가 본 것)인가?

**docker.sock에 대해:** alloy는 컨테이너 로그를 읽으려고 Docker 소켓을 받는다. `:ro`로 붙여도 소켓으로는 Docker API 전체를 쓸 수 있다. 컨테이너를 만들고 호스트 디렉터리를 붙일 수 있으니 사실상 호스트 관리자 권한이다. 실습 PC에서만 이렇게 쓰고, 운영에서는 로그를 파일이나 로깅 드라이버로 넘기는 방법을 고른다.

## 3. 실행

```bash
docker compose up -d --build --wait
bash check.sh
```

`check.sh`는 3단계 확인에 더해 Prometheus가 앱 3대를 수집하는지, Loki에 LB 로그가 있는지, Grafana가 응답하는지 본다.

브라우저에서 확인한다.

- <http://localhost:9090/targets>: `api` 대상 3개가 `UP`
- <http://localhost:9090/alerts>: 경보 4개가 모두 `Inactive`
- <http://localhost:3000>: `admin`과 `.env`의 `GRAFANA_PASSWORD`로 로그인 → Dashboards → **메모 서비스**

`bash load.sh 30`을 켜고 대시보드를 본다. 오류 패널 두 개와 오류 로그는 비어 있는 것이 정상이다. 앱 패널의 이름은 컨테이너 IP다. `X-Instance`(컨테이너 ID)와 짝을 맞추려면 `docker inspect -f '{{.Name}} {{range .NetworkSettings.Networks}}{{.IPAddress}} {{end}}' $(docker compose ps -q api)`를 쓴다.

## 4. 지표와 로그 직접 보기

대시보드는 쿼리를 그려 줄 뿐이다. 같은 값을 직접 묻는다.

```bash
curl -s localhost:8084/live -o /dev/null
docker compose exec api python -c "import urllib.request as u; print(u.urlopen('http://127.0.0.1:8000/metrics').read().decode())" | grep notes_requests_total
curl -s localhost:9090/api/v1/query --data-urlencode 'query=sum by (status) (rate(notes_requests_total[1m]))'
curl -s -G localhost:3100/loki/api/v1/query --data-urlencode 'query=sum by (status) (count_over_time({service="lb"} | json [5m]))'
```

세 번째는 앱이 센 응답, 네 번째는 LB가 사용자에게 돌려준 응답이다. 둘은 같지 않다. 앱이 멈추면 앱은 아무것도 세지 못하지만 LB는 504를 기록한다. 반대로 앱은 사용자가 보내지 않은 헬스체크(`/live`)도 센다.

**SLO 맛보기:** "가용성 (5분)" 패널은 LB 로그에서 5xx가 아닌 응답의 비율이고, 99% 아래로 내려가면 빨간색이다. 목표를 99%로 잡으면 100건 중 1건까지는 실패해도 된다는 뜻이고, 이 여유를 오류 예산이라 한다. 실습에서는 5분만 보지만 실제 SLO는 30일 같은 긴 기간으로 잡는다.

## 5. 장애 실험

첫 터미널에서 `bash load.sh 60`을 켜 두고 둘째 터미널에서 실행한다. 대시보드(시간 범위 15분, 5초마다 새로 고침)와 <http://localhost:9090/alerts>를 함께 본다. "예상" 칸을 먼저 채운다. 다음 실험 전에 되돌리고 경보가 모두 `Inactive`가 될 때까지 30초쯤 기다린다.

| 실험 | 명령 | 되돌리기 | 예상(켜질 경보, 대시보드 변화) | 실제 |
|---|---|---|---|---|
| A. 앱 1대 중지 | `docker stop notes-obs-api-1` | `docker start notes-obs-api-1` | | |
| B. 앱 1대 멈춤 | `docker pause notes-obs-api-1` | `docker unpause notes-obs-api-1` | | |
| C. DB 중지 | `docker compose stop db` | `docker compose start db` | | |
| D. DB 잠금 30초 | `docker compose exec db psql -U notes -c "BEGIN; LOCK TABLE notes; SELECT pg_sleep(30); COMMIT;"` | 30초 뒤 스스로 풀린다 | | |

D가 끝나면 대시보드만 보고 답한다. 앱은 살아 있었는가? DB는 살아 있었는가? 무엇이 느렸고 언제부터 느렸는가?

<details>
<summary>결과 (실험 후에 펼치기)</summary>

가이드를 만들 때 Git Bash에서 실행해 관찰한 값이다. 초는 명령을 실행한 때부터 5초 간격으로 본 것이다.

- **A:** 10초쯤 그 앱의 `up`이 0이 되고 `ApiInstanceDown`이 `pending`이 됐다. 15초에는 그 앱이 목록에서 아예 사라지고 `ApiInstanceMissing`으로 바뀌었다. 멈춘 컨테이너는 Docker DNS에서 빠지기 때문이다. `ApiInstanceMissing`은 30초에 `firing`. 요청 182건이 모두 200이고, 가장 느린 응답은 1.21초였다(LB가 사라진 앱에 연결을 1초 기다렸다).
- **B:** 5초부터 그 앱의 `up`이 0이고 목록에는 남았다. 멈춘 컨테이너는 DNS에 남기 때문이다. `ApiInstanceDown`이 25초에 `firing`. 요청 156건이 모두 200이고 가장 느린 응답은 3.23초였다. 오류 로그 패널에 LB의 `upstream timed out (110: Operation timed out) while connecting to upstream`이 나왔다. 사용자는 실패를 보지 않았지만 느려졌고, 원인은 로그에만 있었다.
- **C:** 요청 31건 중 **15건이 503**, 가장 느린 응답 5.51초. 요청 수가 적은 것은 응답이 느려서다. `SlowNotes`가 10초에 `pending`, 40초에 `firing`. `HighErrorRate`는 20초에 `pending`, 50초에 `firing`. 오류 로그에 앱의 `DB error: failed to resolve host ...`가 나왔고, `up`은 모두 1이었다. 앱은 살아 있고 DB가 문제라는 뜻이다. 가용성 패널은 95.9%로 빨간색이 됐다.
  - 사용자가 본 오류는 절반 가까이였지만 Prometheus의 오류율은 50초에 23%였다. 앱 지표는 헬스체크(`/live`, 앱마다 3초에 한 번)도 성공으로 세기 때문이다. 사용자 기준의 숫자는 LB 로그에서 나온다.
- **D:** 요청 108건 중 200이 94건, **502가 12건, 504가 2건**, 가장 느린 응답 9.22초. 잠긴 25초 동안 p95는 **0.009초 그대로였고** 경보도 없었다. 잠금이 풀린 30초에야 p95가 10초(히스토그램의 가장 큰 구간)로 뛰었다. 처리 시간은 요청이 끝날 때 기록되므로, 끝나지 않은 요청은 지표에 없다. `SlowNotes`는 `pending`까지만 갔다가 `for: 30s`를 채우기 전에 꺼졌다. 잠긴 동안 먼저 보인 것은 LB 응답 상태 패널의 502·504였다.

정리하면 앱이 멈추면(A, B) `up`이, DB가 멈추면(C) 오류율과 앱 로그가, DB가 느리면(D) LB 로그가 먼저 알려 준다. 하나만 보면 놓치는 장애가 있다.

</details>

## 6. 기록

이 폴더에 `notes.md`를 만들어 남긴다.

```markdown
## 구성도
(요청 경로와 지표·로그 경로를 따로 그린다)

## ADR: 경보를 무엇에 걸 것인가
- 상황:
- 결정: (원인 — up, DB — 과 증상 — 오류율, 응답 시간 — 중 무엇에 거는가)
- 포기한 것:

## 장애 실험
(5번 표)

## 앱 지표와 LB 로그 비교
(C와 D에서 둘이 다르게 보인 것)
```

다음 단계 힌트: 이번 실험에서 앱을 되살린 것은 매번 나였다. 경보가 켜지면 누가 앱을 다시 띄우는가? 지금은 `docker start`를 직접 친다. `/live`가 실패한 앱은 다시 띄우고 `/health`가 실패한 앱은 트래픽에서만 빼는 일을 플랫폼이 맡을 수 있을까? 이 질문이 7단계(Kubernetes)의 출발점이다.

## 막힐 때

| 증상 | 확인 |
|---|---|
| `port is already allocated` | `docker ps`에서 8084, 9090, 3100, 3000을 쓰는 컨테이너 |
| `check.sh`에서 Prometheus 수집 실패 | 방금 켰다면 10초 뒤 다시. <http://localhost:9090/targets>의 오류 메시지 |
| `check.sh`에서 Loki에 LB 로그 없음 | 요청을 보낸 뒤 10초 기다린다. `docker compose logs alloy` |
| Grafana 로그인 실패 | `GRAFANA_PASSWORD`는 Grafana 데이터가 처음 만들어질 때만 적용된다. `docker compose up -d --force-recreate grafana` |
| 대시보드가 비어 있다 | 시간 범위가 최근 15분인지, 요청을 보냈는지 |
| 다른 Compose 프로젝트 이름으로 띄웠더니 로그가 없다 | alloy는 `COMPOSE_PROJECT_NAME`이 가리키는 프로젝트만 모은다. `-p` 대신 환경 변수로 이름을 정한다 |
| Git Bash에서 docker.sock 경로 오류 | `export MSYS_NO_PATHCONV=1` 후 다시 실행 |

## 정리

```bash
docker compose down        # 지표와 로그도 사라진다(볼륨이 없다). 메모는 볼륨에 남는다
docker compose down -v     # 메모까지 삭제한다
```

## 이번에 뺀 것

- **알림 전송(Alertmanager):** 지금 경보는 Prometheus 화면에서만 보인다. 메일이나 메신저로 보내려면 Alertmanager와 받는 곳의 계정·토큰이 필요하다. 이번 질문은 "무엇에 경보를 거는가"였고 "어디로 보내는가"는 별개다.
- **분산 트레이싱(Tempo, OpenTelemetry):** 요청 하나가 여러 서비스를 지나갈 때 쓴다. 지금은 LB → 앱 → DB 한 줄이라 지표와 로그로 충분하다.
- **장기 보관:** Prometheus는 1일만 보관하고 Prometheus·Loki 모두 볼륨이 없다. SLO처럼 30일을 보려면 볼륨과 보관 설정, 디스크 계획이 필요하다.
- **DB 지표(postgres_exporter):** D에서 DB 안을 보면 잠금이 바로 보였을 것이다. 그러나 앱과 LB만으로 원인을 좁히는 연습이 먼저다.
