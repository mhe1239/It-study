# 5단계 실습: 배포 자동화

테스트를 통과한 이미지에만 버전 태그를 붙여 저장소에 올리고, 그 태그로 배포하고 되돌린다. ([전체 로드맵](../../docs/infra-roadmap.md) · [3단계](../03-availability/README.md) · [4단계](../04-cloud-iac/README.md))

```text
코드 ──▶ ci.sh (또는 GitHub Actions)                      deploy.sh <태그>
         테스트 → 빌드 → 푸시 ──▶ registry(:5005) ──▶ 받기 → 한 대씩 교체 → check.sh
         실패하면 여기서 멈춤                          실패하면 옛 태그로 다시 배포
                                                                │
                         클라이언트 ──:8083──▶ lb ──▶ api ×3 ──▶ db
```

**완료 기준**

- [ ] `bash ci.sh v1`, `bash deploy.sh v1` 후 `check.sh`가 모두 `OK`
- [ ] 요청을 계속 보내는 중에 새 버전을 배포해도 모두 `200`
- [ ] 테스트가 깨진 코드는 저장소에 올라가지 않는다
- [ ] 뜨지 않는 버전은 배포가 멈추고, 확인에 실패한 버전은 옛 버전으로 돌아온다
- [ ] 구성도, ADR, 장애 실험 기록 작성
- [ ] (선택) GitHub에 push하면 자동으로 배포된다

**3단계와 달라지는 것**

4단계는 클라우드였지만 이번에는 요금이 들지 않게 PC로 돌아온다. 배울 것은 서버의 위치가 아니라 배포 과정이다.

| | 3단계 | 5단계 |
|---|---|---|
| 이미지 | 배포할 때마다 내 PC에서 빌드 | 테스트를 통과한 이미지만 저장소에 올린다 |
| 버전 | 구분 없음 | 태그(`v1`, GitHub에서는 커밋 해시) |
| `deploy.sh` | 빌드까지 한다 | 빌드하지 않고 태그를 받기만 한다 |
| 실패하면 | 직접 정리 | 새 앱만 지우거나 옛 태그로 다시 배포 |
| 실행하는 사람 | 나 | 나, 또는 push를 받은 GitHub Actions |

## 1. 준비

Docker Desktop을 켜고 Ubuntu 터미널에서 실행한다. WSL 연동은 [2단계 1번](../02-compose/README.md#1-준비)과 같다.

```bash
cd /mnt/c/vscode/Creator/It-study/DevOps/labs/05-cicd
cp .env.example .env
nano .env                # DB_PASSWORD를 바꾼다
docker compose -f registry.yaml up -d --wait    # 이미지 저장소(127.0.0.1:5005)
```

8083, 5005 포트와 별도의 볼륨을 쓰므로 1~3단계 서비스는 켜 두어도 된다.

## 2. 파일 읽기

실행 전에 답을 찾아본다.

- [ci.sh](ci.sh): 테스트는 왜 내 PC가 아니라 컨테이너 안에서 돌리는가? 테스트가 실패하면 저장소에 무엇이 남는가?
- [test_app.py](test_app.py): DB 없이 무엇을 확인하는가? 확인하지 못하는 것은 무엇인가?
- [compose.yaml](compose.yaml): api에 `build:` 줄이 없다. 이미지는 어디서 오는가?
- [deploy.sh](deploy.sh): 지금 실행 중인 버전은 어떻게 알아내는가? 언제 배포를 멈추고, 언제 되돌리는가?

## 3. 첫 배포

```bash
bash ci.sh v1
curl -s localhost:5005/v2/notes-api/tags/list    # {"name":"notes-api","tags":["v1"]}
bash deploy.sh v1        # 마지막에 check.sh를 실행한다
```

이제 `docker compose up`을 직접 쓰지 않는다. compose.yaml에는 어떤 태그를 띄울지 적혀 있지 않고, `deploy.sh`가 정한다.

`deploy.sh`는 첫 배포 뒤로는 앱만 바꾼다. `nginx.conf`나 compose.yaml의 lb, db 설정을 고쳤다면 `docker compose down` 후 다시 배포한다.

## 4. 새 버전 배포와 되돌리기

코드는 그대로 두고 태그만 바꿔 올린다. 이미지에 새긴 버전이 달라 응답으로 구분된다.

```bash
bash ci.sh v2
bash load.sh 45          # 첫 터미널: 상태 코드와 응답한 버전을 센다
bash deploy.sh v2        # 둘째 터미널
```

모두 200이고, 중간부터 v1과 v2가 섞여 응답하다가 v2만 남는다.

되돌리기는 옛 태그를 다시 배포하는 것이다.

```bash
bash deploy.sh v1 && bash deploy.sh v2
```

저장소에 같은 태그는 같은 이미지로 남아 있다. 3단계처럼 코드를 되돌려 다시 빌드하면 그사이 바뀐 기반 이미지나 의존성 때문에 전과 다른 이미지가 나올 수 있다.

## 5. 장애 실험

실행 전에 "예상" 칸을 먼저 채운다. 실험마다 코드를 고치고, 끝나면 `git restore app.py Dockerfile`로 되돌린다.

| 실험 | 고칠 것과 명령 | 예상 | 실제 |
|---|---|---|---|
| A. 테스트가 깨진 코드 | `sed -i 's/return self.reply(400/return self.reply(200/' app.py` 후 `bash ci.sh v3` | | |
| B. 뜨지 않는 버전 | `sed -i 's/app.py"\]/app2.py"]/' Dockerfile` 후 `bash ci.sh v4 && bash deploy.sh v4` | | |
| C. 뜨지만 조회가 깨진 버전 | `sed -i 's/FROM notes ORDER/FROM note ORDER/' app.py` 후 `bash ci.sh v5 && bash deploy.sh v5` | | |
| D. 없는 태그 | `bash deploy.sh v9` | | |
| E. 저장소 중지 | `docker compose -f registry.yaml stop` 후 `bash deploy.sh v1` | | |

B와 C는 첫 터미널에서 `bash load.sh 60`을 켜 두고 실행한다. A 뒤에는 `curl -s localhost:5005/v2/notes-api/tags/list`로 저장소를 확인한다. E가 끝나면 `docker compose -f registry.yaml start`로 저장소를 다시 켠다.

<details>
<summary>결과 (실험 후에 펼치기)</summary>

- **A:** 테스트 2개가 `FAIL`이고 `ci.sh`는 1로 끝난다. 저장소에는 `v1`, `v2`만 있다. 깨진 코드는 이미지가 되지 못한다.
- **B:** 테스트와 빌드는 통과한다. 테스트는 소스 코드를 검사할 뿐 이미지를 실행해 보지 않기 때문이다. `deploy.sh`는 6초쯤 뒤 `container ... is unhealthy`로 멈추고 새 앱만 지운다. 요청 86건이 모두 200이고 모두 v2가 응답했다. 가장 느린 응답은 약 2초였다. LB가 막 생긴 새 앱에 연결을 시도했다가 다른 앱으로 넘겼기 때문이다.
- **C:** 새 앱은 `healthy`가 된다. 헬스체크는 `/live`만 보기 때문이다. 옛 앱을 모두 내린 뒤 `check.sh`의 "메모 조회"가 503으로 실패하고, `deploy.sh`가 v2를 다시 배포한다. 요청 175건 중 **80건이 503**이었다. 되돌리기 전까지 약 25초 동안 사용자가 실패를 겪었다.
- **D:** 받기 단계에서 `not found`로 멈춘다. 실행 중인 v2는 그대로다.
- **E:** v1 이미지가 PC에 있는데도 배포가 실패한다. `deploy.sh`가 먼저 저장소에서 받기 때문이다. 서비스는 계속 200이다. 저장소는 요청 경로에는 없지만 배포와 되돌리기의 단일 장애점이다.

B는 교체 전에 막혔고 C는 교체 후에야 알았다. 확인이 늦을수록 되돌려도 이미 실패를 겪은 사용자가 생긴다.

</details>

## 6. (선택) push로 배포

GitHub Actions가 테스트와 빌드를 하고, 내 PC의 **self-hosted 러너**가 `deploy.sh`를 실행한다. [github/notes-cd.yml](github/notes-cd.yml)을 읽고 시작한다. 작업 세 개는 `ci.sh` 1번, 2~3번, `deploy.sh`에 각각 대응한다.

> 이 절은 가이드를 만들 때 실제 GitHub에서 실행하지 않았다. 워크플로의 test 작업만 [act](https://github.com/nektos/act)로 확인했다.

1. 로컬 배포를 내린다. 같은 Compose 프로젝트를 쓰는데 저장소 주소가 달라 옛 태그를 찾지 못한다.

   ```bash
   docker compose down
   ```

2. 실습용 **비공개** 저장소를 만들고 이 폴더를 루트로 올린다. 공개 저장소에 self-hosted 러너를 붙이면 남이 보낸 코드가 내 PC에서 실행될 수 있다.

   ```bash
   cp -r . ~/notes-cd && cd ~/notes-cd
   rm -f .env && mkdir -p .github/workflows && mv github/notes-cd.yml .github/workflows/
   git init -b main && git add . && git commit -m "feat: notes cd"
   gh repo create notes-cd --private --source . --push
   gh secret set DB_PASSWORD        # 값을 묻는다. .env의 값과 달라도 된다
   ```

   첫 push라 워크플로가 돌지만 러너가 없어 deploy 작업은 기다린다.

3. 저장소의 **Settings → Actions → Runners → New self-hosted runner**에서 Linux를 고르고, 나오는 명령을 Ubuntu에서 그대로 실행한다. 마지막 `./run.sh`가 떠 있는 동안만 러너가 일한다.
4. 기다리던 deploy 작업이 끝나면 확인한다.

   ```bash
   curl -s localhost:8083/health      # version이 커밋 해시
   ```

5. `app.py`를 고쳐 push한다. Actions 탭에서 test → build → deploy가 차례로 돈다. A 실험처럼 테스트를 깨서 push하면 build와 deploy는 건너뛴다.
6. 되돌리기: Actions 탭에서 이전 성공 실행을 열고 **Re-run all jobs**를 누른다. 그 커밋의 이미지로 다시 배포된다.

끝나면 러너 터미널에서 `Ctrl+C`로 멈추고, Settings의 Runners에서 러너를 지운다.

## 7. 기록

이 폴더에 `notes.md`를 만들어 남긴다.

```markdown
## 구성도
(코드에서 서비스까지: 테스트, 저장소, 배포, 되돌리기 경로)

## ADR: 태그를 붙인 이미지로 배포한다
- 상황:
- 결정:
- 포기한 것:

## 장애 실험
(5번 표)

## 3단계 배포와 비교
(무엇을 빌드하고, 누가 실행하고, 실패하면 어떻게 되는가)
```

마지막 항목의 힌트: C에서 실패를 안 것은 `load.sh`를 켜 두었기 때문이다. 켜 두지 않았다면 언제 알았을까? `check.sh`는 배포하는 순간만 본다. 배포하고 한 시간 뒤에 느려지기 시작하면 누가 알려 주는가? 이 질문이 6단계(관측성)의 출발점이다.

## 막힐 때

| 증상 | 확인 |
|---|---|
| `port is already allocated` | `docker ps`에서 8083이나 5005를 쓰는 컨테이너 |
| 푸시에서 `connection refused`나 `i/o timeout` | 저장소가 꺼졌다. `docker compose -f registry.yaml up -d --wait` |
| 배포에서 `not found` | `ci.sh`를 안 했거나 태그가 틀렸다. `curl -s localhost:5005/v2/notes-api/tags/list` |
| `notes-api:unset`을 받으려 함 | `docker compose up`을 직접 실행했다. `bash deploy.sh <태그>`를 쓴다 |
| `첫 배포라 되돌릴 버전이 없습니다` | 고친 뒤 새 태그로 다시 배포한다 |
| Git Bash에서 `the working directory 'C:/Program Files/Git/src' is invalid` | 경로가 바뀌었다. `export MSYS_NO_PATHCONV=1` 후 다시 실행 |
| 러너에서 `docker: command not found` | Ubuntu에서 Docker를 못 쓴다. WSL 연동을 켠다 |

## 정리

```bash
docker compose down                         # 메모는 볼륨에 남는다
docker compose down -v                      # 메모까지 삭제한다
docker compose -f registry.yaml down -v     # 저장소에 올린 이미지까지 삭제한다
docker image rm $(docker image ls -q localhost:5005/notes-api)   # PC에 있는 앱 이미지를 삭제한다
```

6번을 했다면 러너를 지우고, 필요 없으면 `gh repo delete notes-cd`로 실습 저장소를 지운다. GHCR의 `notes-api` 패키지는 GitHub 프로필의 Packages에서 따로 지운다.

## 이번에 뺀 것

- **canary, blue-green:** C처럼 교체 후에 문제를 알면 이미 실패가 나간다. 일부 요청만 새 버전에 보내려면 LB가 비율을 나눠야 한다. 7단계에서 다시 볼 후보다.
- **DB 구조 변경:** 배포 중에는 옛 버전과 새 버전이 같은 DB를 쓴다. 테이블을 바꾸는 배포는 두 버전이 모두 동작하게 여러 번에 나눠야 하는데, 그 자체로 큰 주제다.
- **스테이징 환경:** 운영과 같은 환경에 먼저 배포해 보는 단계다. PC 한 대에서는 운영과 구분되지 않는다.
- **이미지 취약점 검사와 서명:** 파이프라인에 넣을 수 있지만 이번 질문(막고 되돌리기)과는 별개다.
