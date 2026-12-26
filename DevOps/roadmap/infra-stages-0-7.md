# 인프라 아키텍처 로드맵 0~7단계

작은 메모 앱 하나(API + DB)의 인프라를 단계마다 한 번씩 진화시킨다. 학습 방법과 주의 사항은 [로드맵 개요](../docs/infra-roadmap.md)에 있다.

## 0단계. 기초

- **아키텍처:** 요청 한 번의 경로
- **배울 것:** Linux, TCP/IP, DNS, HTTP/TLS, 포트
- **넘어가는 기준:** 브라우저에서 서버까지의 경로를 그리고 `curl`, `ss`, `dig`로 확인

## 1단계. 단일 서버

- **아키텍처:** Nginx → 앱 → DB
- **배울 것:** reverse proxy, systemd, 로그, 백업
- **넘어가는 기준:** 앱이 죽어도 자동 복구되고, DB 백업을 실제로 복원
- **실습:** [01-single-server](../labs/01-single-server/README.md)

## 2단계. 컨테이너

- **아키텍처:** Docker Compose로 분리
- **배울 것:** 이미지, 네트워크, 볼륨, 설정 분리
- **넘어가는 기준:** 명령 하나로 전체를 재현
- **실습:** [02-compose](../labs/02-compose/README.md)

## 3단계. 확장·가용성

- **아키텍처:** LB → 앱 N대 → DB/캐시
- **배울 것:** stateless, 헬스체크, 단일 장애점(SPOF)
- **넘어가는 기준:** 앱 1대를 꺼도 서비스 유지

## 4단계. 클라우드 + IaC

- **아키텍처:** VPC, public/private subnet, 관리형 DB
- **배울 것:** 네트워크 설계, IAM, 비용, Terraform
- **넘어가는 기준:** `destroy` 후 `apply`로 똑같이 복구

## 5단계. 배포 자동화

- **아키텍처:** CI/CD 파이프라인
- **배울 것:** 테스트, 이미지 레지스트리, 롤백
- **넘어가는 기준:** push로 배포되고, 실패한 배포를 롤백

## 6단계. 관측성

- **아키텍처:** 메트릭·로그·알림
- **배울 것:** Prometheus, Grafana, Loki, SLO
- **넘어가는 기준:** 일부러 낸 장애의 원인을 대시보드로 찾기

## 7단계. Kubernetes

- **아키텍처:** 클러스터 + GitOps
- **배울 것:** Deployment, Service, Ingress, ArgoCD
- **넘어가는 기준:** 3~6단계 구성을 옮기고 장단점 설명
