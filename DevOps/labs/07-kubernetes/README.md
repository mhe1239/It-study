# 7단계 실습: Kubernetes

3단계에서 손으로 하던 일(앱 여러 대 띄우기, 죽은 앱 다시 켜기, DB가 끊긴 앱 빼기, 순서대로 교체하기)을 Kubernetes에 맡기고, 무엇을 얻고 무엇을 잃는지 설명한다. ([전체 로드맵](../../docs/infra-roadmap.md) · [3단계](../03-availability/README.md) · [6단계](../06-observability/README.md))

```text
클라이언트 ──127.0.0.1:8085──▶ kind 제어 노드 :30085 (NodePort)
                                   │
                       Service notes-api (app=notes-api인 Ready Pod로 분산)
                                   │
              ┌────────────────────┼────────────────────┐
              ▼                    ▼                    ▼
        api Pod (v1)         api Pod (v1)         api Pod (v1)     ← Deployment, 작업 노드 2대에 흩어짐
              │  liveness /live · readiness /health   │
              └────────────────────┬────────────────────┘
                                   ▼
                         Service db ──▶ db-0 (StatefulSet) ──▶ PVC 1Gi
       Secret notes-db(.env) · ConfigMap notes-schema(schema.sql)       네임스페이스 notes
```

**완료 기준**

- [ ] `check.sh`가 모두 `OK`
- [ ] 장애 실험 A~E의 결과를 예상하고 확인한다
- [ ] 롤링 업데이트 중 실패한 요청이 없고, `preStop`을 빼면 무엇이 달라지는지 설명한다
- [ ] canary로 새 버전에 일부 요청만 보낸다
- [ ] 3~6단계와 비교한 장단점을 `notes.md`에 쓴다

**3~6단계와 달라지는 것**

| 하던 일 | 3~6단계 | 7단계 |
|---|---|---|
| 앱 여러 대 | Compose `replicas: 3` | Deployment `replicas: 3`. 노드 여러 대에 나눠 띄운다 |
| 상태 확인 | Compose `healthcheck` 하나 | liveness(`/live`, 실패하면 다시 시작)와 readiness(`/health`, 실패하면 트래픽에서 뺌)로 나뉜다 |
| 분산 | Nginx 컨테이너와 `nginx.conf` | Service. Ready인 Pod 목록을 Kubernetes가 관리한다 |
| 무중단 배포 | 3단계 `deploy.sh`, 5단계 파이프라인이 한 대씩 교체 | `RollingUpdate` 전략. `kubectl set image` 한 줄 |
| 비밀값 | `.env`를 컨테이너 환경 변수로 | `.env`로 Secret을 만들고 Pod가 참조한다 |
| DB 데이터 | 이름 있는 볼륨 | StatefulSet + PersistentVolumeClaim |
| 죽은 앱 | `restart: unless-stopped`, 6단계 경보를 보고 내가 `docker start` | 원하는 상태(3대)와 다르면 Kubernetes가 새 Pod를 만든다 |
| 배포 대상 | PC 한 대의 Docker | 노드 3대(kind는 Docker 컨테이너 3개로 흉내 낸다) |

## 1. 준비

Docker Desktop을 켜고 Ubuntu 터미널에서 실행한다. WSL 연동은 [2단계 1번](../02-compose/README.md#1-준비)과 같다. `kind`(Docker 안에 클러스터를 만든다)와 `kubectl`(클러스터에 명령한다)을 설치한다.

```bash
# kind v0.33.0
curl -Lo kind https://kind.sigs.k8s.io/dl/v0.33.0/kind-linux-amd64
chmod +x kind && sudo mv kind /usr/local/bin/
# kubectl v1.37.0 (클러스터와 버전을 맞춘다)
curl -LO https://dl.k8s.io/release/v1.37.0/bin/linux/amd64/kubectl
chmod +x kubectl && sudo mv kubectl /usr/local/bin/
kind version && kubectl version --client
```

Windows에서 직접 쓰려면 PowerShell에서 `winget install Kubernetes.kind`, `kubectl`은 Docker Desktop에 들어 있다.

```bash
cd /mnt/c/vscode/Creator/It-study/DevOps/labs/07-kubernetes
cp .env.example .env
nano .env                                   # DB_PASSWORD를 바꾼다
kind create cluster --name notes --config kind.yaml
kubectl get nodes                           # 3대가 Ready
```

클러스터 이미지(약 1GB)를 처음 받으므로 몇 분 걸린다. 8085 포트만 쓰므로 1~6단계 서비스는 켜 두어도 된다. `kind create cluster`는 `kubectl`의 현재 대상(context)을 `kind-notes`로 바꾼다. 다른 클러스터를 쓰고 있었다면 `kubectl config get-contexts`로 확인한다.

## 2. 파일 읽기

실행 전에 답을 찾아본다.

- [kind.yaml](kind.yaml): 노드는 몇 대인가? 내 PC의 8085로 들어온 요청은 어느 노드의 어느 포트로 가는가?
- [kustomization.yaml](kustomization.yaml): `.env`와 `schema.sql`은 각각 무엇이 되는가? 이름 뒤에 해시를 붙이지 않게 한 이유는?
- [k8s/db.yaml](k8s/db.yaml): DB는 왜 Deployment가 아니라 StatefulSet인가? Pod를 지워도 메모가 남는 이유는? `schema.sql`은 언제 실행되는가(3단계 함정 "`DB_PASSWORD`를 바꾼 뒤 503"과 같은 조건이다)?
- [k8s/api.yaml](k8s/api.yaml):
  - liveness와 readiness는 각각 어떤 경로를 보고, 실패하면 무엇을 하는가? 3단계 [`/live`와 `/health`](../03-availability/README.md)의 구분과 비교한다.
  - `maxSurge: 1`, `maxUnavailable: 0`이면 교체 중 Ready인 Pod는 최소 몇 대인가?
  - `preStop`의 5초 동안 무슨 일이 일어나는가?
  - Service의 `selector`에는 `track`이 없다. 무엇을 위해서인가?
- [app.py](app.py): 6단계와 무엇이 다른가? `SIGTERM`을 받으면 처리 중인 요청은 어떻게 되는가?
- [build.sh](build.sh): 레지스트리 없이 이미지를 클러스터에 어떻게 넣는가?

## 3. 실행

```bash
bash build.sh v1          # 이미지를 빌드하고 kind 노드에 넣는다
kubectl apply -k .        # kustomization.yaml이 가리키는 것을 모두 만든다
kubectl -n notes get pods -o wide
bash check.sh
```

`check.sh`는 배포 완료(`rollout status`), NodePort → 앱 → DB 경로의 상태 코드, 30번 요청에 앱 2대 이상이 응답하는지를 본다. 방금 만들었다면 DB가 준비될 때까지 앱이 `0/1`이다. 30초쯤 뒤 다시 실행한다.

자주 쓰는 명령:

```bash
kubectl -n notes get pods -w                 # 상태 변화를 계속 본다(Ctrl+C로 끝)
kubectl -n notes describe pod <이름>          # 맨 아래 Events에 probe 실패, 재시작 이유가 나온다
kubectl -n notes logs deploy/notes-api       # Pod 하나의 로그
kubectl -n notes get endpointslices          # Service가 요청을 보내는 Pod IP
```

## 4. 장애 실험

첫 터미널에서 `bash load.sh 60`을 켜 두고 둘째 터미널에서 실행한다. 셋째 터미널에 `kubectl -n notes get pods -w`를 띄워 두면 보기 쉽다. "예상" 칸을 먼저 채운다. 실험마다 되돌린 뒤 `bash check.sh`로 확인하고 다음으로 간다.

| 실험 | 명령 | 되돌리기 | 예상(Pod 상태, 사용자 응답) | 실제 |
|---|---|---|---|---|
| A. 앱 Pod 1개 삭제 | `kubectl -n notes delete pod <api Pod 하나>` | 필요 없다 | | |
| B. 롤링 업데이트 | `bash build.sh v2 && kubectl -n notes set image deploy/notes-api api=notes-api:v2` | `kubectl apply -k .` | | |
| C. `preStop` 없이 교체 | 아래 참고 | `kubectl apply -k .` | | |
| D. DB 중지 | `kubectl -n notes scale statefulset db --replicas=0` | `kubectl -n notes scale statefulset db --replicas=1` | | |
| E. liveness를 `/health`로 바꾸고 DB 중지 | 아래 참고 | DB를 켜고 `kubectl apply -k .` | | |

C는 `preStop`을 지운 뒤 같은 이미지로 다시 교체한다. 차이가 한 번에 안 보일 수 있으니 두세 번 반복한다.

```bash
kubectl -n notes patch deploy notes-api --type=json \
  -p='[{"op":"remove","path":"/spec/template/spec/containers/0/lifecycle"}]'
kubectl -n notes rollout status deploy/notes-api
# load.sh를 켜고
kubectl -n notes rollout restart deploy/notes-api
```

E는 liveness를 DB까지 보는 `/health`로 바꾼 뒤 D처럼 DB를 끈다. 2분쯤 `get pods -w`의 `RESTARTS`를 본다. DB를 다시 켠 뒤 첫 200이 나올 때까지의 시간도 잰다.

```bash
kubectl -n notes patch deploy notes-api --type=json \
  -p='[{"op":"replace","path":"/spec/template/spec/containers/0/livenessProbe/httpGet/path","value":"/health"}]'
kubectl -n notes rollout status deploy/notes-api
kubectl -n notes scale statefulset db --replicas=0
```

<details>
<summary>결과 (실험 후에 펼치기)</summary>

가이드를 만들 때 Windows의 Git Bash에서 실행해 관찰한 값이다. Windows `curl`이 느려 요청 수가 Ubuntu보다 적다.

- **A:** 3초 뒤 새 Pod가 이미 `Running`이었고, 지운 Pod는 `Terminating`으로 남아 있었다. 요청 94건이 모두 200, 가장 느린 응답 0.24초. 3단계에서는 내가 `docker start`를 쳐야 3대로 돌아왔다.
- **B:** 요청 186건이 모두 200, 가장 느린 응답 0.25초. v1이 19건, v2가 167건으로 교체 중 두 버전이 섞여 응답했다. `rollout status`는 3.4초 만에 끝났다. 3단계 `deploy.sh`가 하던 "한 대 띄우고, 준비되면 한 대 내리기"를 `maxSurge`·`maxUnavailable`이 대신한다.
- **C:** `preStop`이 없을 때 두 번 교체해 62건 중 **3건**, 125건 중 **1건**이 실패(`000`, 연결 실패)했다. 첫 번째는 가장 느린 응답이 10.00초(`load.sh`의 시간 제한)였다. `preStop`을 되돌리고 세 번 교체했을 때는 124·125·124건이 모두 200이었다.
  - Pod를 지우면 "Service에서 빼기"와 "컨테이너에 `SIGTERM` 보내기"가 동시에 시작된다. 노드마다 있는 kube-proxy가 목록을 고치기 전에 앱이 먼저 닫히면, 그 사이 들어온 요청은 닫힌 Pod로 간다. `preStop`의 5초는 목록이 고쳐질 때까지 기다리는 시간이다. `app.py`의 `SIGTERM` 처리는 이미 받은 요청을 마치는 일이고, 새로 오는 요청은 막지 못한다. 둘 다 필요하다.
- **D:** 15초 뒤 앱 3대가 모두 `0/1 Running`, **RESTARTS는 0 그대로**였다. 사용자 요청은 15건 모두 `000`(연결 실패)이었고 `/live`도 마찬가지였다. Ready인 Pod가 하나도 없으면 Service가 보낼 곳이 없기 때문이다. 3단계에서는 앱이 503을 돌려줬다(그 편이 "DB 문제"라는 정보가 더 있다). DB를 켜자 6초 안에 3대 모두 `1/1`이 됐고, 처음 `check.sh`가 저장한 메모가 그대로 있었다(PVC).
- **E:** 20초에 RESTARTS 1, 40초에 3, 60초에는 `CrashLoopBackOff`였다. 재시작해도 DB는 살아나지 않는데 Kubernetes는 계속 앱을 다시 켰고, 실패가 반복되자 다음 재시작까지 기다리는 시간을 늘렸다. DB를 켠 뒤에도 앱이 대기 중이라 **첫 200까지 약 50초** 더 걸렸다(D는 6초). 3단계에서 `/live`와 `/health`를 나눈 이유가 이것이다. liveness에는 "다시 켜면 나아지는 것"만 넣는다.

노드 장애(`docker stop notes-worker`)는 표에 넣지 않았다. Kubernetes는 노드가 응답하지 않아도 기본 5분을 기다린 뒤에야 그 노드의 Pod를 다른 노드로 옮긴다. 해 보려면 5분 넘게 `get pods -o wide -w`를 보고, 끝나면 `docker start notes-worker`.

</details>

## 5. canary

5단계에서 뺀 canary 배포를 해 본다. [k8s/canary.yaml](k8s/canary.yaml)은 v2 Pod 1대를 띄우는 별도 Deployment다. Service가 `app=notes-api`만 보므로 기존 3대와 함께 요청을 받는다.

```bash
kubectl apply -k .                      # 실험 B·E에서 바꾼 것을 v1로 되돌린다
bash build.sh v2                        # 실험 B를 했다면 생략
kubectl apply -f k8s/canary.yaml
kubectl -n notes get pods -L track
bash load.sh 40                         # v2가 몇 건인가?
kubectl delete -f k8s/canary.yaml       # 문제가 있으면 canary만 지운다
```

검증 때는 요청 123건 중 v1 97건, **v2 26건(약 21%)**이었다. Pod 4대 중 1대이므로 약 1/4이다. 비율은 Pod 수로만 정해진다. "1%만"처럼 Pod 수와 상관없는 비율이나 "특정 사용자만"은 Service로 할 수 없고, Ingress·Gateway API나 서비스 메시가 필요하다. 지표를 보고 자동으로 늘리거나 되돌리는 일(Argo Rollouts 등)도 이번에는 내가 한다.

## 6. 기록

이 폴더에 `notes.md`를 만들어 남긴다.

```markdown
## 구성도
(노드, Service, Pod, PVC의 관계. 8085로 들어온 요청이 어디를 거치는가)

## ADR: 이 메모 앱에 Kubernetes를 쓸 것인가
- 상황:
- 결정:
- 포기한 것:

## 장애 실험
(4번 표와 canary 결과)

## 3~6단계와 비교한 장단점
- Kubernetes가 대신해 준 것: (deploy.sh, 재시작, LB 설정 등)
- 새로 생긴 것: (YAML 양, 배울 개념, 클러스터 자체의 운영, 디버깅 경로)
- 같은 문제를 Compose로 풀 때와 비교한 비용:
- 나라면 언제 쓰는가:
```

7단계를 끝내는 기준은 "3~6단계 구성을 옮기고 장단점 설명"이다. 마지막 칸에는 "앱 1개, 서버 1대"인 지금 규모와, 서비스가 여러 개이고 팀이 여러 개인 규모를 나누어 답한다.

## 막힐 때

| 증상 | 확인 |
|---|---|
| `kind create cluster`에서 포트 오류 | 8085를 쓰는 프로그램. `kind.yaml`의 `hostPort`를 바꾸면 `check.sh`·`load.sh`의 주소도 바꾼다 |
| Pod가 `ErrImagePull`, `ImagePullBackOff` | `bash build.sh <태그>`를 했는지. 클러스터 이름이 `notes`가 아니면 `KIND_CLUSTER=<이름> bash build.sh v1` |
| 앱이 계속 `0/1` | DB가 `1/1`인지. `kubectl -n notes describe pod <api Pod>`의 Events에 readiness 실패 이유 |
| DB가 `CrashLoopBackOff` | `kubectl -n notes logs db-0`. `.env`가 없으면 `kubectl apply -k .`부터 실패한다 |
| `.env`의 `DB_PASSWORD`를 바꾼 뒤 앱이 503 | 3단계와 같은 함정이다. 비밀번호는 빈 PVC에만 적용된다. `kubectl delete -k .` 후 `kubectl -n notes delete pvc data-db-0`(메모 삭제)하고 다시 `apply` |
| `check.sh` 분산 실패 | Pod가 3대 모두 `1/1`인지. 방금 교체했다면 잠시 뒤 다시 |
| `kubectl`이 엉뚱한 클러스터에 명령 | `kubectl config current-context`가 `kind-notes`인지 |
| Git Bash에서 `/spec/...` 경로가 바뀜 | `export MSYS_NO_PATHCONV=1` |

## 정리

```bash
kind delete cluster --name notes        # 노드, Pod, PVC가 모두 사라진다. 메모도 삭제된다
docker rmi notes-api:v1 notes-api:v2    # PC에 남은 이미지
```

클러스터를 남긴 채 앱만 지우려면 `kubectl delete -k .`(PVC는 남는다).

## 이번에 뺀 것

- **Ingress·Gateway API:** 로드맵 표에는 Ingress가 있지만 kind에는 기본 컨트롤러가 없다. 많이 쓰던 ingress-nginx는 지원이 끝났고(2026년 3월), 대신 Gateway API 컨트롤러를 따로 골라 설치해야 한다. 경로·도메인이 하나뿐인 지금은 NodePort로 충분하다. 서비스가 둘 이상이 되거나 TLS를 붙일 때 다룬다. → [8단계](../08-gitops/README.md)에서 다룬다.
- **GitOps(ArgoCD):** 저장소의 YAML을 클러스터가 스스로 따라가게 한다. ArgoCD 설치, 저장소 접근 권한, 이미지 태그를 저장소에 다시 쓰는 흐름까지 5단계만큼의 범위가 따로 필요하다. 지금은 `kubectl apply -k .`가 같은 역할을 손으로 한다. → [8단계](../08-gitops/README.md)에서 다룬다.
- **6단계 관측성 스택 옮기기:** 보통 helm으로 kube-prometheus-stack을 설치하는데, 도구가 하나 더 늘고 6단계 설정을 그대로 쓸 수 없다. `/metrics`는 그대로 있으니 다음에 붙일 수 있다.
- **HPA(자동 확장):** metrics-server를 설치해야 하고, 이 앱에는 대수를 늘릴 만한 부하가 없다.
- **관리형 클러스터(EKS 등):** 제어 노드 요금이 시간마다 나온다. 4단계의 비용 규칙을 따르고, 로컬 kind로 배울 것을 먼저 배운다.
- **DB 고가용성:** db는 1대다. StatefulSet은 이름과 디스크를 고정해 줄 뿐 복제는 하지 않는다. DB는 4단계처럼 관리형을 쓰거나 운영자(operator)를 따로 고른다.
