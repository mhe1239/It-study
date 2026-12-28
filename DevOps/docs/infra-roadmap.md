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

## 주의

- Kubernetes를 먼저 시작하지 않는다. 3단계의 문제를 겪지 않으면 YAML 암기가 되기 쉽다.
- 4단계는 요금이 나올 수 있다. 예산 알림부터 설정하고, 실습 후 `destroy` 한다.
- [README.ko.md](../awesome-devops-platform-ko/output/README.ko.md)는 학습 순서가 아니라 도구 목록이다. 해당 단계에서 도구를 고를 때 찾아본다.
