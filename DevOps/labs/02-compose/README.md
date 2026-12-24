# 2단계 실습: Docker Compose

1단계의 Nginx, 앱, DB를 각각 컨테이너로 나누고, 서버 구성 전체를 파일로 적는다. ([전체 로드맵](../../docs/infra-roadmap.md) · [1단계](../01-single-server/README.md))

```text
                      ┌──── front ────┐┌──── back ────┐
클라이언트 ──:8080──▶ web(Nginx) ──▶ api(메모 앱) ──▶ db(PostgreSQL) ──▶ 볼륨 db-data
```

`web`과 `db`는 같은 네트워크에 없으므로 서로 접속할 수 없다.

**완료 기준**

- [ ] `docker compose up` 한 번으로 전체가 뜨고 `bash check.sh`가 모두 `OK`
- [ ] 컨테이너를 모두 지웠다 다시 만들어도 메모가 남음
- [ ] 볼륨까지 지운 뒤 백업으로 복원
- [ ] 구성도, ADR, 장애 실험 기록 작성

**1단계와 달라지는 것**

| | 1단계 | 2단계 |
|---|---|---|
| 설치 | `apt install` | 이미지 |
| 자동 복구 | systemd `Restart=always` | `restart: unless-stopped` |
| 앱 → DB | Unix socket, 비밀번호 없음 | 네트워크, 비밀번호 필요 |
| 외부 차단 | `127.0.0.1`에만 열기 | `ports`를 적지 않기 |
| 데이터 위치 | 서버 디스크 | 볼륨 |

## 1. 준비

1. Windows에서 Docker Desktop을 켠다.
2. **Settings → Resources → WSL integration**에서 `Ubuntu-24.04`를 켜고 적용한다.
3. Ubuntu 터미널에서 확인한다. 이후 명령도 모두 여기서 실행한다.

```bash
cd /mnt/c/Creator/It-study/It-study/DevOps/labs/02-compose
docker version           # Client와 Server가 모두 나와야 한다
docker compose version
```

8080 포트를 쓰므로 1단계 서비스(80)는 켜 두어도 된다.

## 2. 설정 분리

```bash
docker compose config    # 실패해야 정상: DB_PASSWORD가 없다
cp .env.example .env
nano .env                # 비밀번호를 바꾼다
docker compose config    # 최종 설정이 출력된다. 비밀번호도 보이니 공유하지 않는다
```

`.env`는 `.gitignore`에 있어 커밋되지 않는다. 코드는 같고 환경마다 다른 값만 밖으로 뺀 것이다.

## 3. 파일 읽기

실행 전에 답을 찾아본다.

- [Dockerfile](Dockerfile): `requirements.txt`를 `app.py`보다 먼저 복사하는 이유는? 앱은 어떤 사용자로 실행되는가?
- [compose.yaml](compose.yaml): 외부에 열린 포트는 몇 개인가? `api`는 `db`가 어떤 상태가 될 때까지 기다리는가?
- [nginx.conf](nginx.conf): 1단계의 `127.0.0.1:8000`이 왜 `api:8000`으로 바뀌었는가?

## 4. 실행

```bash
docker compose up -d --build --wait
docker compose ps
bash check.sh
curl -d '{"body":"첫 메모"}' http://localhost:8080/notes
```

1단계에서 친 설치·등록 명령이 이 한 줄로 바뀌었다. Windows 브라우저에서도 `http://localhost:8080/notes`를 열어 본다.

## 5. 네트워크 경계 확인

```bash
curl http://localhost:8080/health                               # 성공
docker compose exec web wget -qO- http://api:8000/health        # 성공: 같은 front 네트워크
docker compose exec web getent hosts db; echo $?                # 2: web에서는 db라는 이름조차 찾을 수 없다
docker compose exec api python -c 'import socket; print(socket.gethostbyname("db"))'   # IP가 나온다
```

앱은 컨테이너 안에서 `0.0.0.0`으로 열려 있지만 `ports`가 없어 밖에 공개되지 않는다. 1단계에서 `127.0.0.1`이 하던 일을 네트워크가 대신한다.

## 6. 새 버전 배포

`app.py`에서 `{"status": "ok"}`를 `{"status": "ok", "version": 2}`로 바꾼 뒤 실행한다.

```bash
docker compose up -d --build
curl http://localhost:8080/health
```

빌드 출력에서 `CACHED`인 단계와 아닌 단계를 비교한다. 앱 컨테이너가 교체되는 순간에 들어온 요청은 어떻게 될까? 확인 후 코드는 원래대로 되돌리고 다시 실행한다.

## 7. 장애 실험

실행 전에 "예상" 칸을 먼저 채운다.

| 실험 | 명령 | 예상 | 실제 |
|---|---|---|---|
| A. 앱 비정상 종료 | `docker compose exec api sh -c 'kill 1'` | | |
| B. 앱 정상 중지 | `docker compose stop api` | | |
| C. DB 중지 | `docker compose stop db` | | |
| D. 비밀번호 변경 | `DB_PASSWORD=other docker compose up -d` | | |

실험마다 바로 한 번, 5초 뒤에 한 번 확인한다.

```bash
curl -i http://localhost:8080/health
docker compose ps -a
docker compose logs --tail 20 api
```

다음 실험 전에 `docker compose up -d --wait`로 복구한다.

<details>
<summary>결과 (실험 후에 펼치기)</summary>

- **A:** 잠깐 502가 나온 뒤 200. Docker가 컨테이너를 다시 시작한다.
- **B:** 계속 502. 사람이 멈춘 컨테이너는 되살리지 않는다. 1단계 B와 같은 원칙이다.
- **C:** 503. DB를 켜면 앱을 다시 시작하지 않아도 회복된다.
- **D:** 503. `POSTGRES_PASSWORD`는 **볼륨이 비어 있을 때만** 적용된다. 앱은 새 비밀번호를 쓰는데 DB에는 옛 비밀번호가 남아 있다. 설정 파일을 바꿔도 이미 저장된 상태는 바뀌지 않는다.

</details>

## 8. 데이터는 어디에 있는가

```bash
docker compose down              # 컨테이너와 네트워크 삭제
docker compose up -d --wait
curl http://localhost:8080/notes # 메모가 남아 있다
```

이제 볼륨까지 지운다. 백업을 먼저 만든다.

```bash
docker compose exec -T db pg_dump -U notes -Fc notes > ~/notes-compose.dump
ls -l ~/notes-compose.dump       # 0바이트가 아닌지 확인

docker compose down -v           # 볼륨 삭제: 실습용 사고
docker compose up -d --wait
curl http://localhost:8080/notes # []

docker compose exec -T db pg_restore -U notes -d notes --clean --if-exists < ~/notes-compose.dump
curl http://localhost:8080/notes # 메모가 돌아온다
```

`--clean --if-exists`는 복원 전에 기존 테이블을 지운다. 새 볼륨에는 `schema.sql`이 만든 빈 테이블이 이미 있기 때문이다.

**도전:** 1단계의 `~/notes.dump`를 같은 방법으로 넣으면 단일 서버에서 컨테이너로 데이터를 옮기게 된다. 지금 있는 메모는 1단계 메모로 바뀐다.

## 9. 기록

이 폴더에 `notes.md`를 만들어 남긴다.

```markdown
## 구성도
(네트워크 2개, 공개 포트, 볼륨)

## ADR: DB도 컨테이너로 실행하고 데이터는 볼륨에 둔다
- 상황:
- 결정:
- 포기한 것:

## 장애 실험
(7번 표)

## 1단계보다 나아진 것 / 그대로인 것
```

마지막 항목의 힌트: `api`를 멈추면 여전히 502다. 앱을 여러 개 띄우면 해결될까? 그때 메모는 어디에 있어야 하는가? 이 질문이 3단계(확장·가용성)의 출발점이다.

## 막힐 때

| 증상 | 확인 |
|---|---|
| Ubuntu에서 `docker`를 찾을 수 없음 | Docker Desktop 실행 여부, 1번의 WSL integration |
| `port is already allocated` | `docker ps`에서 8080을 쓰는 컨테이너 |
| 502 | `docker compose ps -a`, `docker compose logs api` |
| 503 | `docker compose logs api`에 `password authentication failed`가 있으면 7번 D |
| `schema.sql`을 고쳤는데 반영되지 않음 | 볼륨이 비어 있는 첫 실행에만 적용된다 |

## 정리

```bash
docker compose down                  # 메모는 볼륨에 남는다
docker compose down -v --rmi local   # 메모와 빌드한 이미지까지 삭제한다
```

## 이번에 뺀 것

- **HTTPS, 백업 자동화:** 1단계와 같은 이유로 뺐다.
- **비밀번호 전용 관리 도구:** 환경 변수로 넣은 비밀번호는 `docker inspect`로 볼 수 있다. 운영 환경이라면 별도의 비밀 관리 방법이 필요하다.
