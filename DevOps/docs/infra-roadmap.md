# 인프라 아키텍처 학습 로드맵

작은 메모 앱 하나(API + DB)의 인프라를 단계마다 한 번씩 진화시킨다. 앞 단계의 한계를 직접 겪은 뒤 다음 구조로 넘어간다.

| 단계 | 아키텍처 | 배울 것 | 넘어가는 기준 |
|---|---|---|---|
| 0. 기초 | 요청 한 번의 경로 | Linux, TCP/IP, DNS, HTTP/TLS, 포트 | 브라우저에서 서버까지의 경로를 그리고 `curl`, `ss`, `dig`로 확인 |
| [1. 단일 서버](../labs/01-single-server/README.md) | Nginx → 앱 → DB | reverse proxy, systemd, 로그, 백업 | 앱이 죽어도 자동 복구되고, DB 백업을 실제로 복원 |
| [2. 컨테이너](../labs/02-compose/README.md) | Docker Compose로 분리 | 이미지, 네트워크, 볼륨, 설정 분리 | 명령 하나로 전체를 재현 |
| [3. 확장·가용성](../labs/03-availability/README.md) | LB → 앱 N대 → DB/캐시 | stateless, 헬스체크, 단일 장애점(SPOF) | 앱 1대를 꺼도 서비스 유지 |
| [4. 클라우드 + IaC](../labs/04-cloud-iac/README.md) | VPC, public/private subnet, 관리형 DB | 네트워크 설계, IAM, 비용, Terraform | `destroy` 후 `apply`로 똑같이 복구 |
| [5. 배포 자동화](../labs/05-cicd/README.md) | CI/CD 파이프라인 | 테스트, 이미지 레지스트리, 롤백 | push로 배포되고, 실패한 배포를 롤백 |
| [6. 관측성](../labs/06-observability/README.md) | 메트릭·로그·알림 | Prometheus, Grafana, Loki, SLO | 일부러 낸 장애의 원인을 대시보드로 찾기 |
| [7. Kubernetes](../labs/07-kubernetes/README.md) | 클러스터 | Deployment, Service, probe, StatefulSet, canary | 3~6단계 구성을 옮기고 장단점 설명 |
| [8. GitOps](../labs/08-gitops/README.md) | Argo CD + Gateway API | GitOps(pull 배포), selfHeal, HTTPRoute weight canary | push만으로 canary를 내보내고 `git revert`로 되돌림 |

0단계는 따로 끝내려 하지 말고, 1단계를 하다가 막히는 개념부터 채운다.

4단계부터 실습 가이드를 만들 때는 [핸드오프](lab-handoff.md)의 규칙을 따른다.

## 단계마다 남길 것

1. **구성도:** 요청 흐름과 네트워크 경계
2. **결정 기록(ADR) 한 장:** 무엇을 왜 골랐고, 무엇을 포기했는지
3. **장애 실험:** 하나를 일부러 끄고 예상과 실제 결과를 비교

## 공부하는 법

### 한 단계를 도는 순서

README는 모두 같은 순서로 되어 있다([가이드 형식](lab-handoff.md#가이드-형식)). 그 순서대로 돈다.

1. **파일 읽기 질문:** 실행 전에 설정 파일을 열고 답을 적는다. 모르는 칸은 비워 두고 실행 뒤 다시 본다.
2. **실행:** 명령마다 결과를 한 줄 예상하고 친다. 결과가 다르면 다음 절로 넘어가지 않는다.
3. **장애 실험:** "예상" 칸을 먼저 채운다. 접힌 결과는 내 "실제"를 적은 뒤에 연다. 틀린 예상에서 가장 많이 배운다.
4. **`notes.md`:** 위의 세 가지를 남기고, 끝의 힌트 질문에 답한 뒤 다음 단계로 간다.

### 막혔을 때

먼저 README의 "막힐 때" 표를 앞 구간부터 확인한다(예: [1단계](../labs/01-single-server/README.md#막힐-때)). 그래도 모르면 요청이 어느 구간에서 멈췄는지 찾고, 그 구간의 0단계 개념으로 돌아간다.

| 증상 | 돌아갈 개념 | 확인 |
|---|---|---|
| 이름을 찾지 못한다 | DNS | `dig`, `getent hosts` |
| 연결 거부, 시간 초과 | 포트, 듣는 주소, 프로세스 | `ss -ltnp`, `curl -v` |
| 502, 504 | reverse proxy와 upstream | upstream 주소로 직접 `curl` |
| 503 | 앱과 DB 연결 | 앱 로그 |
| 인증서 오류 | TLS | `curl -v`, `openssl s_client` |

개념을 채웠으면 `notes.md`에 무엇을 몰랐는지 한 줄 적고 실습으로 돌아간다.

### 단계당 시간

처음 하는 사람 기준의 대략이다. 잰 값이 아니다.

- 1단계: 하루. 0단계 개념을 채우는 시간이 가장 많이 든다.
- 2·3·5·6단계: 반나절~하루
- 4단계: 설치와 파일 읽기 반나절, `apply`부터 `destroy`까지 반나절. 뒤쪽은 같은 날 끝낸다.
- 7·8단계: 하루. 처음에 클러스터 이미지를 받는 데 몇 분 걸린다.

### 4단계 비용

시작 전에 [1. 비용과 안전 규칙](../labs/04-cloud-iac/README.md#1-비용과-안전-규칙)을 읽는다. `apply`하는 날에는 `destroy`와 `leftovers.sh`까지 마칠 시간을 비워 두고 시작한다.

### 미확인 항목도 공부다

가이드를 만들 때 실행하지 못한 것이 셋 있다. 결과 대신 예상만 적혀 있다. 직접 돌려 보고 관찰한 값을 `notes.md`에 적는다. 예상과 다르면 원인을 찾는 것까지가 실습이다.

- **4단계 실제 AWS `apply`:** 가이드 7번의 "예상 결과"를 실제 값과 비교한다([4단계](../labs/04-cloud-iac/README.md)).
- **5단계 GitHub 러너 배포:** [6. (선택) push로 배포](../labs/05-cicd/README.md#6-선택-push로-배포)
- **8단계 Git 서버 멈추기:** [4. 장애 실험](../labs/08-gitops/README.md#4-장애-실험) 표 아래 문단

## 주의

- Kubernetes를 먼저 시작하지 않는다. 3단계의 문제를 겪지 않으면 YAML 암기가 되기 쉽다.
- 4단계는 요금이 나올 수 있다. 예산 알림부터 설정하고, 실습 후 `destroy` 한다.
- [README.ko.md](../awesome-devops-platform-ko/output/README.ko.md)는 학습 순서가 아니라 도구 목록이다. 해당 단계에서 도구를 고를 때 찾아본다.
