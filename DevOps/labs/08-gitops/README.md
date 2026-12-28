# 8단계 실습: GitOps + Gateway API

7단계에서 내가 치던 `kubectl apply`를 Argo CD에 맡긴다. 저장소에 commit하면 클러스터가 따라오고, 되돌리기는 `git revert`다. 입구는 NodePort 대신 Gateway API로 바꿔, 7단계에서 못 한 "Pod 수와 상관없는 비율"의 canary를 해 본다. ([전체 로드맵](../../docs/infra-roadmap.md) · [7단계](../07-kubernetes/README.md) · [5단계](../05-cicd/README.md))

```text
내 PC ── git push ──127.0.0.1:8088──▶ Git 서버 Pod (네임스페이스 git)
                                          ▲ 3분마다 읽는다
                                     Argo CD (네임스페이스 argocd) ── 저장소와 다르면 맞춘다 ──┐
                                                                                            ▼
클라이언트 ──127.0.0.1:8086──▶ Envoy (Gateway web) ── HTTPRoute notes ──┬─ 90 ─▶ notes-api-stable ──▶ api Pod v1 ×3
                                                                       └─ 10 ─▶ notes-api-canary ──▶ api Pod v2 ×1
                                                                                     │
                                                    Service db ──▶ db-0 (StatefulSet) ──▶ PVC 1Gi
                              Secret notes-db는 저장소 밖에서 직접 만든다              네임스페이스 notes
```

**완료 기준**

- [ ] `check.sh`가 모두 `OK`
- [ ] `kubectl apply` 없이 `git push`만으로 v2 canary를 10% 내보내고, 100%로 올린다
- [ ] 장애 실험 A~C의 결과를 예상하고 확인한다
- [ ] 잘못된 배포를 `git revert`로 되돌린다
- [ ] 5·7단계 배포 방식과 비교한 장단점을 `notes.md`에 쓴다

**7단계와 달라지는 것**

| 하던 일 | 7단계 | 8단계 |
|---|---|---|
| 배포 | 내가 `kubectl apply -k .` | 저장소에 push하면 Argo CD가 적용한다 |
| 클러스터를 바꿀 권한 | 내 PC의 `kubectl` | 클러스터 안의 Argo CD. 사람은 저장소만 고친다 |
| 손으로 바꾼 것 | 그대로 남는다 | Argo CD가 저장소 상태로 되돌린다(selfHeal) |
| 되돌리기 | `kubectl rollout undo` 또는 다시 `apply` | `git revert` 후 push. 기록이 저장소에 남는다 |
| 입구 | Service `NodePort` | Gateway(Envoy) + HTTPRoute |
| canary 비율 | Pod 수로 정한다(4대 중 1대 = 25%) | HTTPRoute의 `weight`로 정한다(Pod 수와 무관) |
| 비밀값 | `.env`로 kustomize가 Secret을 만든다 | 저장소에 넣지 않는다. `kubectl create secret`으로 따로 만든다 |

## 1. 준비

7단계의 `kind`, `kubectl`을 그대로 쓴다. 새로 설치하는 프로그램은 없고, Argo CD와 Envoy Gateway는 클러스터 안에 설치한다. Ubuntu 터미널 기준이며, Windows Git Bash에서도 된다(아래 "막힐 때" 참고).

```bash
cd /mnt/c/vscode/Creator/It-study/DevOps/labs/08-gitops
cp .env.example .env
nano .env                                    # DB_PASSWORD를 바꾼다
kind create cluster --name gitops --config kind.yaml
kubectl config current-context               # kind-gitops
```

8086(Gateway), 8088(Git 서버)만 쓰고 클러스터 이름도 다르므로 7단계 `notes` 클러스터는 켜 두어도 된다. 둘을 오가면 `kubectl config use-context kind-gitops`로 대상을 확인한다.

클러스터 안에 플랫폼 세 가지를 설치한다. 앱이 아니라 "앱이 올라갈 바닥"이라 저장소(GitOps) 밖에서 한 번만 한다.

```bash
# Envoy Gateway v1.10.1 (Gateway API CRD 포함)
kubectl apply --server-side -f https://github.com/envoyproxy/gateway/releases/download/v1.10.1/install.yaml
# Argo CD v3.6.7
kubectl create namespace argocd
kubectl apply -n argocd --server-side --force-conflicts \
  -f https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.7/manifests/install.yaml
# Git 서버: 이미지를 만들어 노드에 넣고 띄운다
docker build -t notes-git:v1 git-server
kind load docker-image notes-git:v1 --name gitops
kubectl apply -f platform/git-server.yaml

kubectl -n envoy-gateway-system wait --for=condition=Available deploy/envoy-gateway --timeout=300s
kubectl -n argocd wait --for=condition=Available deploy --all --timeout=400s
kubectl apply -f platform/gateway.yaml
kubectl get gateway -A                       # PROGRAMMED가 True
```

## 2. 파일 읽기

실행 전에 답을 찾아본다.

- [kind.yaml](kind.yaml): 내 PC에서 들어오는 포트는 두 개다. 각각 누가 쓰는가?
- [platform/git-server.yaml](platform/git-server.yaml): Argo CD는 이 저장소를 어떤 주소로 읽는가? 내 PC는 어떤 주소로 push하는가? 인증이 없어도 괜찮은 이유는?
- [platform/gateway.yaml](platform/gateway.yaml):
  - GatewayClass, Gateway, (앱 쪽의) HTTPRoute는 각각 누가 만드는가? 7단계 "이번에 뺀 것"의 Ingress와 무엇이 다른가?
  - `externalTrafficPolicy: Cluster`를 지우면 8086 요청은 어떻게 되는가? 내 PC의 요청은 어느 노드로 들어오고, Envoy Pod는 어느 노드에 있는가?
- [platform/argocd-app.yaml](platform/argocd-app.yaml): `prune`, `selfHeal`은 각각 무엇을 하는가? 둘 다 끄면 Argo CD는 무엇만 하는가?
- [deploy/](deploy/kustomization.yaml): 이 폴더가 Git 서버에 올라가는 저장소가 된다. 7단계 `kustomization.yaml`에 있던 `secretGenerator`는 어디로 갔는가? `canary.yaml`은 있는데 `resources`에 없다. 무엇을 위해서인가?
- [deploy/route.yaml](deploy/route.yaml): `weight`가 90과 10이면, canary Pod를 3대로 늘렸을 때 비율은 어떻게 되는가(7단계와 비교)?

## 3. 실행

비밀값은 저장소에 넣지 않으므로 먼저 직접 만든다. 앱은 7단계와 같은 이미지다.

```bash
bash build.sh v1
kubectl create namespace notes
kubectl -n notes create secret generic notes-db --from-env-file=.env
```

`deploy/`를 복사해 배포 저장소를 만들고 클러스터 안 Git 서버에 push한다. 이 저장소(It-study) 안에서 하지 않는다. 배포 저장소는 따로 있어야 앱 코드와 배포 기록이 섞이지 않는다.

```bash
mkdir ~/notes-deploy && cp -r deploy/. ~/notes-deploy && cd ~/notes-deploy
git init -b main
git config sendpack.sideband false           # Windows Git이 git://로 push할 때 멈추는 것을 막는다
git add . && git commit -m "notes v1"
git remote add origin git://127.0.0.1:8088/notes.git
git push -u origin main
cd -                                         # 08-gitops로 돌아온다
kubectl apply -f platform/argocd-app.yaml    # Argo CD에 이 저장소를 맡긴다. 앱에 대한 kubectl apply는 이것이 마지막이다
```

```bash
kubectl -n argocd get application notes -w   # SYNC STATUS Synced, HEALTH Healthy까지(Ctrl+C로 끝)
kubectl -n notes get pods
bash check.sh
```

`check.sh`는 Argo CD 상태가 `Synced Healthy`인지, Gateway → 앱 → DB 경로의 상태 코드, 30번 요청에 앱 2대 이상이 응답하는지를 본다. 방금 만들었다면 DB가 준비될 때까지 30초쯤 걸린다.

Argo CD 화면도 본다. 리소스 사이의 관계와 저장소와의 차이(diff)가 그림으로 나온다.

```bash
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d; echo
kubectl -n argocd port-forward svc/argocd-server 8087:443   # https://127.0.0.1:8087, 사용자 admin
```

자주 쓰는 명령:

```bash
# Argo CD는 저장소를 약 3분마다 읽는다. 기다리지 않으려면 바로 읽게 한다
kubectl -n argocd annotate application notes argocd.argoproj.io/refresh=normal --overwrite
kubectl -n argocd get application notes      # SYNC STATUS, HEALTH STATUS
kubectl -n notes get httproute notes -o yaml # status에 Gateway가 받아들였는지 나온다
```

### push로 canary 내보내기

v2 이미지를 노드에 넣고, 배포 저장소만 고친다.

```bash
bash build.sh v2
cd ~/notes-deploy
nano kustomization.yaml       # resources에 - canary.yaml 추가
nano route.yaml               # stable weight 90, 아래에 notes-api-canary(port 80) weight 10 추가
git commit -am "canary v2 10%" && git push
cd - && bash load.sh 60       # v2가 몇 %인가?
```

`route.yaml`의 `rules`는 이렇게 된다.

```yaml
    - backendRefs:
        - name: notes-api-stable
          port: 80
          weight: 90
        - name: notes-api-canary
          port: 80
          weight: 10
```

문제가 없으면 `weight`를 0과 100으로 바꿔 push한다. 끝까지 올렸다면 `api.yaml`의 이미지를 v2로 바꾸고, canary를 `resources`에서 빼고, `weight`를 원래대로 되돌린다. 모두 commit으로 남는다. `git log`가 곧 배포 기록이다.

검증 때는 `refresh` 없이 push한 뒤 canary Pod가 준비되기까지 **134초** 걸렸다. 20초 동안 62건 중 v2가 11건(18%), 이어서 40초 동안 125건 중 7건(6%)이었다. 합치면 187건 중 18건(약 10%)이다. 비율은 요청마다 확률로 정해지므로 요청이 적으면 크게 흔들린다.

## 4. 장애 실험

첫 터미널에서 `bash load.sh 60`을 켜 두고 둘째 터미널에서 실행한다. 셋째 터미널에 `kubectl -n argocd get application notes -w`를 띄워 두면 보기 쉽다. "예상" 칸을 먼저 채운다. 실험마다 되돌린 뒤 `bash check.sh`로 확인하고 다음으로 간다.

| 실험 | 명령 | 되돌리기 | 예상(Argo CD 상태, Pod, 사용자 응답) | 실제 |
|---|---|---|---|---|
| A. 손으로 바꾸기 | `kubectl -n notes scale deploy/notes-api --replicas=1` | 필요 없다 | | |
| B. 없는 이미지 태그를 push | `api.yaml`의 `notes-api:v1`을 `v9`로 바꿔 commit, push, `refresh` | `git revert HEAD` 후 push, `refresh` | | |
| C. Argo CD를 멈춘 채 손으로 바꾸기 | 아래 참고 | Argo CD를 다시 켠다 | | |

C는 Argo CD의 판단을 맡은 컨트롤러를 끄고 A와 같은 일을 한다. 컨트롤러를 켠 뒤 3대로 돌아올 때까지 시간을 잰다.

```bash
kubectl -n argocd scale statefulset argocd-application-controller --replicas=0
kubectl -n notes scale deploy/notes-api --replicas=1
curl -s http://localhost:8086/health; echo
kubectl -n argocd get application notes      # 상태가 무엇으로 보이는가?
kubectl -n argocd scale statefulset argocd-application-controller --replicas=1
```

<details>
<summary>결과 (실험 후에 펼치기)</summary>

가이드를 만들 때 Windows의 Git Bash에서 실행해 관찰한 값이다.

- **A:** **2초** 만에 `replicas`가 3으로 돌아왔다. Argo CD 기록에는 `initiatedBy: automated`로 남았다. 다만 되돌리기 전에 Pod 2대는 이미 지워졌고, 새 Pod 2대가 다시 만들어졌다. selfHeal은 "바뀌지 않게 막기"가 아니라 "바뀐 뒤 되돌리기"다. 막으려면 사람의 `kubectl` 쓰기 권한 자체를 뺀다(RBAC).
- **B:** 45초 뒤 새 Pod 1대가 `ImagePullBackOff`, 기존 v1 Pod 3대는 `Running` 그대로였고 요청 30건이 모두 200이었다. 7단계 `maxUnavailable: 0` 덕분이다. Argo CD는 **`Synced Progressing`**이었다. Synced는 "저장소대로 적용했다"는 뜻일 뿐 "잘 돈다"는 뜻이 아니다. 저장소가 틀리면 틀린 대로 Synced다. `git revert` 후 push하자 30초 안에 `Synced Healthy`, Pod 3대 `Running`이었다. 고장 난 commit과 되돌린 commit이 모두 기록에 남는다.
- **C:** 컨트롤러가 꺼진 동안에도 앱은 200을 돌려줬다. Argo CD는 앱을 띄우는 길에 있지 않고, 바꾸는 길에만 있다. 그동안 `replicas`는 1 그대로였고, 상태는 꺼지기 전 그대로 **`Synced Healthy`**로 보였다(오래된 정보다). 컨트롤러를 켠 뒤 3대로 돌아오기까지 **약 2분 50초** 걸렸다. A는 2초였다. 켜진 동안에는 바뀌는 순간을 지켜보다 바로 되돌리지만, 꺼진 동안 바뀐 것은 몇 분마다 하는 전체 비교에서야 찾는다.

Git 서버를 멈추는 실험(`kubectl -n git scale deploy/git --replicas=0`)은 검증하지 않았다(미확인). 예상: 앱은 그대로 돌고, Argo CD는 저장소를 읽지 못한다는 오류를 띄우며, 그동안 push한 변경은 적용되지 않는다.

</details>

## 5. 기록

이 폴더에 `notes.md`를 만들어 남긴다.

```markdown
## 구성도
(git push에서 Pod가 바뀌기까지, 8086 요청이 v1·v2로 나뉘기까지)

## ADR: 배포를 push 방식(5단계)으로 할 것인가, pull 방식(GitOps)으로 할 것인가
- 상황:
- 결정:
- 포기한 것:

## 장애 실험
(4번 표와 canary 결과)

## 5·7단계와 비교
- 클러스터를 바꿀 수 있는 것(사람, CI, Argo CD)과 그 권한:
- 배포 기록과 되돌리기:
- 새로 생긴 것: (Argo CD 자체의 운영, 저장소 두 개, 비밀값 관리, 반영까지의 지연)
```

로드맵의 마지막 단계다. "넘어가는 기준"의 마지막 칸 대신, 5단계 CD 파이프라인이 이 구조에서는 무엇을 해야 하는지(이미지를 만든 뒤 클러스터가 아니라 배포 저장소의 태그를 고친다) 한 문단으로 정리한다.

## 막힐 때

| 증상 | 확인 |
|---|---|
| `git push`가 끝나지 않는다(Windows Git) | `git config sendpack.sideband false`. Git for Windows가 `git daemon`에 push할 때 멈춘다 |
| `git push`가 `does not appear to be a git repository` | Git 서버 Pod가 `Running`인지, `kubectl -n git logs deploy/git` |
| Git 서버 Pod가 `CrashLoopBackOff`, 로그에 `'daemon' is not a git command` | `alpine/git` 이미지에는 `git daemon`이 없다. `git-server/Dockerfile`로 만든 `notes-git:v1`인지 |
| push했는데 바뀌지 않는다 | 3분까지는 정상이다. `refresh` 명령으로 바로 읽게 하고, `get application notes`의 `SYNC STATUS`와 `kubectl -n argocd describe application notes`의 `Conditions` |
| 8086이 응답하지 않는다 | `kubectl get gateway -A`의 `PROGRAMMED`, HTTPRoute `status`, Envoy Service의 `externalTrafficPolicy`가 `Cluster`인지 |
| HTTPRoute가 `Accepted`가 아니다 | Gateway의 `allowedRoutes`가 다른 네임스페이스를 받는지, `parentRefs`의 이름과 네임스페이스 |
| 앱이 `0/1`, Events에 Secret이 없다 | `kubectl -n notes get secret notes-db`. 저장소 밖에서 만드는 것이라 클러스터를 새로 만들면 다시 만든다 |
| Argo CD 화면이 열리지 않는다 | `port-forward`를 켠 터미널이 살아 있는지. 인증서는 자체 서명이라 브라우저 경고는 정상이다 |
| Git Bash에서 `kubectl exec`의 `/srv/...` 경로가 바뀜 | `export MSYS_NO_PATHCONV=1` |

## 정리

```bash
kind delete cluster --name gitops            # Argo CD, Gateway, Git 서버, 메모가 모두 사라진다
docker rmi notes-api:v1 notes-api:v2 notes-git:v1
rm -rf ~/notes-deploy                        # 배포 저장소(클러스터 안 Git 서버의 원본은 이미 지워졌다)
```

## 이번에 뺀 것

- **CI가 배포 저장소를 고치는 흐름:** 5단계 파이프라인이 이미지 태그를 배포 저장소에 commit하게 하려면 CI에 저장소 쓰기 권한과 레지스트리가 필요하다. 이번에는 내가 손으로 고친다. Argo CD Image Updater가 이 일을 하는 도구다.
- **TLS:** Gateway에 인증서(cert-manager 등)를 붙이는 일. 도메인이 없는 로컬 실습에서는 자체 서명뿐이라 뺐다.
- **지표를 보고 자동으로 비율을 올리거나 되돌리기:** Argo Rollouts, Flagger. 6단계 지표와 이어지는 다음 주제다.
- **비밀값을 저장소에 안전하게 넣기:** Sealed Secrets, External Secrets. 지금은 저장소 밖에서 손으로 만든다.
- **Argo CD 권한 나누기:** 사용자·프로젝트별 권한, SSO. `admin` 하나로 한다.
- **여러 클러스터·환경(dev/prod):** 폴더나 브랜치로 나누는 방식이 있다. 클러스터가 하나뿐이다.
