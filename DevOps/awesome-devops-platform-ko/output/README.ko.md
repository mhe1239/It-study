# Awesome DevOps Platform Engineering [![Awesome](https://awesome.re/badge.svg)](https://awesome.re)

> 현대적인 클라우드 네이티브 인프라와 개발자 플랫폼 구축을 위한 DevOps Platform Engineering 도구, 관행, 리소스의 엄선된 목록

Platform Engineering은 클라우드 네이티브 시대에 소프트웨어 엔지니어링 조직의 셀프서비스 역량을 가능하게 하는 툴체인과 워크플로를 설계·구축하는 분야. 이 목록은 팀이 Internal Developer Platforms(IDP)를 구축하고 GitOps를 구현하며 개발자를 위한 골든 패스(golden path)를 만드는 데 도움이 되는 도구와 관행에 초점.

## 목차

- [플랫폼 엔지니어링 기초](#platform-engineering-fundamentals)
- [Internal Developer Platforms (IDPs)](#internal-developer-platforms-idps)
- [개발자 포털](#developer-portals)
- [GitOps 도구](#gitops-tools)
- [플랫폼 오케스트레이션](#platform-orchestration)
- [Infrastructure as Code](#infrastructure-as-code)
- [클라우드 개발 키트](#cloud-development-kits)
- [Service Mesh & 네트워킹](#service-mesh--networking)
- [프로그레시브 딜리버리](#progressive-delivery)
- [관측성(Observability) 플랫폼](#observability-platforms)
- [보안 & 컴플라이언스](#security--compliance)
- [비용 관리](#cost-management)
- [멀티클라우드 & 하이브리드](#multi-cloud--hybrid)
- [개발자 경험 도구](#developer-experience-tools)
- [플랫폼 템플릿 & 블루프린트](#platform-templates--blueprints)
- [시크릿 관리](#secrets-management)
- [Policy as Code](#policy-as-code)
- [환경 관리](#environment-management)
- [플랫폼 지표 & 분석](#platform-metrics--analytics)
- [DevOps의 AI & 자동화](#ai--automation-in-devops)
- [멀티클라우드 관리](#multi-cloud-management)
- [재해 복구 & 백업](#disaster-recovery--backup)
- [팀 협업 & 커뮤니케이션](#team-collaboration--communication)
- [개발자 경험 도구](#developer-experience-tools)
- [학습 리소스](#learning-resources)
- [커뮤니티](#communities)

## 플랫폼 엔지니어링 기초

### 도서 & 가이드
- [Platform Engineering](https://www.oreilly.com/library/view/platform-engineering/9781098141578/) - 견고한 클라우드 플랫폼 구축.
- [Team Topologies](https://teamtopologies.com/) - 빠른 흐름을 위한 비즈니스 및 기술 팀 조직화.
- [Platform Engineering Fundamentals](https://university.platformengineering.org/) - 인증 프로그램 및 종합 가이드.
- [Internal Developer Platforms Guide](https://internaldeveloperplatform.org/) - IDP 구축에 관한 종합 리소스.

### 아티클 및 논문
- [플랫폼 엔지니어링이란?](https://platformengineering.org/blog/what-is-platform-engineering) - 정의 및 원칙.
- [플랫폼 엔지니어링 블로그](https://platformengineering.org/blog) - 최신 아티클 및 업계 인사이트.
- [플랫폼 툴링 생태계](https://platformengineering.org/platform-tooling) - IDP에 적합한 도구 선택 가이드.

## 내부 개발자 플랫폼(IDP)

### 오픈소스 플랫폼
- [Backstage](https://backstage.io/) - Spotify가 개발한 개발자 포털 구축용 오픈 플랫폼.
- [Humanitec Platform Orchestrator](https://humanitec.com/) - 동적 내부 개발자 플랫폼 오케스트레이터.
- [Kratix](https://kratix.io/) - Kubernetes 기반 플랫폼 구축 프레임워크.
- [Otomi](https://otomi.io/) - Kubernetes용 셀프 호스팅 PaaS.
- [KubeVela](https://kubevela.io/) - OAM 기반 애플리케이션 딜리버리 플랫폼.
- [Gimlet](https://gimlet.io/) - GitOps 기반 애플리케이션 배포 플랫폼.
- [Qovery](https://www.qovery.com/) - AWS, GCP, Azure에서 애플리케이션을 배포하기 위한 플랫폼.
- [mogenius](https://mogenius.com/) - 가상 DevOps 플랫폼.

### 상용 플랫폼
- [Port](https://www.getport.io/) - 셀프 서비스 액션을 지원하는 개발자 포털.
- [Cortex](https://www.cortex.io/) - 서비스 카탈로그를 갖춘 내부 개발자 포털.
- [Configure8](https://www.configure8.io/) - 개발자 포털 및 서비스 카탈로그.
- [OpsLevel](https://www.opslevel.com/) - 서비스 카탈로그 및 개발자 포털.

## 개발자 포털

### 서비스 카탈로그
- [Backstage Software Catalog](https://backstage.io/docs/features/software-catalog/) - 중앙 집중식 시스템 모델.
- [Port Service Catalog](https://www.getport.io/product/service-catalog) - 포괄적인 서비스 레지스트리.
- [ServiceNow Service Catalog](https://www.servicenow.com/) - 엔터프라이즈 서비스 관리.

### 문서화 플랫폼
- [Docusaurus](https://docusaurus.io/) - 유지보수가 쉬운 문서 웹사이트.
- [MkDocs](https://www.mkdocs.org/) - Markdown 기반 프로젝트 문서화.
- [ReadMe](https://readme.com/) - 인터랙티브 개발자 허브.
- [Stoplight](https://stoplight.io/) - API 설계 및 문서화 플랫폼.

## GitOps 도구

### GitOps 오퍼레이터
- [ArgoCD](https://argoproj.github.io/cd/) - Kubernetes용 선언적 GitOps CD.
- [Flux](https://fluxcd.io/) - Kubernetes용 GitOps 툴킷.
- [Fleet](https://fleet.rancher.io/) - Kubernetes용 대규모 GitOps.
- [Weave GitOps](https://www.weave.works/product/gitops/) - 엔터프라이즈 GitOps 플랫폼.

### GitOps 프레임워크
- [Crossplane](https://crossplane.io/) - 클라우드 네이티브 컨트롤 플레인.
- [Config Sync](https://cloud.google.com/anthos/config-management/docs/config-sync) - Google의 Kubernetes용 GitOps.
- [Kustomize](https://kustomize.io/) - Kubernetes 네이티브 구성 관리.
- [Helm](https://helm.sh/) - Kubernetes용 패키지 관리자.

## 플랫폼 오케스트레이션

### 워크플로 오케스트레이션
- [Temporal](https://temporal.io/) - 워크플로 오케스트레이션 플랫폼.
- [Argo Workflows](https://argoproj.github.io/workflows/) - 컨테이너 네이티브 워크플로 엔진.
- [Apache Airflow](https://airflow.apache.org/) - 워크플로를 프로그래밍 방식으로 작성하는 플랫폼.
- [Prefect](https://www.prefect.io/) - 현대적인 워크플로 오케스트레이션.
- [Dagster](https://dagster.io/) - 머신러닝을 위한 데이터 오케스트레이터.

### 리소스 오케스트레이션
- [Kubernetes](https://kubernetes.io/) - 컨테이너 오케스트레이션 플랫폼.
- [Nomad](https://www.nomadproject.io/) - 간단하고 유연한 워크로드 오케스트레이터.
- [Docker Swarm](https://docs.docker.com/engine/swarm/) - Docker에 내장된 컨테이너 오케스트레이션.
- [Apache Mesos](https://mesos.apache.org/) - 분산 시스템 커널.

## Infrastructure as Code

### 프로비저닝 도구
- [Terraform](https://www.terraform.io/) - Infrastructure as Code 소프트웨어 도구.
- [OpenTofu](https://opentofu.org/) - 오픈소스 Terraform 포크.
- [Pulumi](https://www.pulumi.com/) - 프로그래밍 언어를 사용하는 Infrastructure as Code.
- [Ansible](https://www.ansible.com/) - 자동화 플랫폼.
- [Terragrunt](https://terragrunt.gruntwork.io/) - DRY 구성을 위한 Terraform 래퍼.
- [Terramate](https://terramate.io/) - Terraform 오케스트레이션 및 코드 생성.

### Policy as Code
- [Open Policy Agent](https://www.openpolicyagent.org/) - 클라우드 네이티브 환경을 위한 정책 엔진.
- [Kyverno](https://kyverno.io/) - Kubernetes 네이티브 정책 관리.
- [Polaris](https://www.fairwinds.com/polaris) - Kubernetes 모범 사례 검증.
- [Conftest](https://www.conftest.dev/) - 구조화된 구성 데이터에 대한 테스트 작성.
- [Checkov](https://www.checkov.io/) - Infrastructure as Code를 위한 정적 분석.

## 클라우드 개발 키트

### 멀티 클라우드 CDK
- [AWS CDK](https://aws.amazon.com/cdk/) - AWS용 클라우드 개발 키트
- [Azure Bicep](https://github.com/Azure/bicep) - Azure 리소스 배포용 DSL
- [Google Cloud Deployment Manager](https://cloud.google.com/deployment-manager) - 인프라 배포 서비스
- [Pulumi CDK](https://www.pulumi.com/docs/intro/concepts/programming-model/) - 멀티 클라우드 IaC
- [CDKTF](https://developer.hashicorp.com/terraform/cdktf) - Terraform용 CDK

### Kubernetes CDK
- [CDK8s](https://cdk8s.io/) - 코드로 Kubernetes 애플리케이션 정의
- [Kubernetes Operators](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/) - 애플리케이션별 컨트롤러
- [Kubebuilder](https://kubebuilder.io/) - Kubernetes API 구축용 SDK

## Service Mesh 및 네트워킹

### Service Mesh 플랫폼
- [Istio](https://istio.io/) - 서비스 연결, 보안, 제어 및 관측
- [Linkerd](https://linkerd.io/) - 초경량, 보안 우선 Service Mesh
- [Consul](https://www.consul.io/) - Service Mesh 및 서비스 디스커버리
- [Cilium](https://cilium.io/) - eBPF 기반 네트워킹, 관측성(Observability) 및 보안
- [Kuma](https://kuma.io/) - 범용 Service Mesh

### API 게이트웨이
- [Kong](https://konghq.com/) - 클라우드 네이티브 API 게이트웨이
- [Traefik](https://traefik.io/) - 모던 HTTP 리버스 프록시 및 로드 밸런서
- [NGINX](https://www.nginx.com/) - 웹 서버 및 리버스 프록시
- [Envoy](https://www.envoyproxy.io/) - 클라우드 네이티브 고성능 엣지/미들/서비스 프록시
- [Tyk](https://tyk.io/) - API 게이트웨이 및 관리 플랫폼

## 점진적 배포

### 기능 플래그
- [LaunchDarkly](https://launchdarkly.com/) - 기능 관리 플랫폼
- [Unleash](https://www.getunleash.io/) - 오픈소스 기능 토글 서비스
- [Flagsmith](https://flagsmith.com/) - 오픈소스 기능 플래그 플랫폼
- [Split](https://www.split.io/) - 기능 전달 플랫폼
- [Flipt](https://flipt.io/) - 셀프 호스팅 기능 플래그 애플리케이션

### 카나리 배포
- [Flagger](https://flagger.app/) - 점진적 배포용 Kubernetes Operator
- [Argo Rollouts](https://argoproj.github.io/rollouts/) - Kubernetes용 점진적 배포
- [Spinnaker](https://spinnaker.io/) - 멀티 클라우드 지속적 전달 플랫폼
- [Keptn](https://keptn.sh/) - 지속적 전달을 위한 이벤트 기반 컨트롤 플레인

## 관측성(Observability) 플랫폼

### 메트릭 및 모니터링
- [Prometheus](https://prometheus.io/) - 모니터링 시스템 및 시계열 데이터베이스.
- [Grafana](https://grafana.com/) - 멀티플랫폼 분석 및 모니터링.
- [Datadog](https://www.datadoghq.com/) - 모니터링 및 보안 플랫폼.
- [New Relic](https://newrelic.com/) - 관측성(Observability) 플랫폼.
- [SiteWatcher](https://github.com/NikKurkov/sitewatcher) - 공개 상태 페이지를 제공하는 셀프 호스팅 웹사이트 가용성 및 만료 모니터링.
- [Thanos](https://thanos.io/) - 고가용성 Prometheus 구성.

### 분산 트레이싱
- [Jaeger](https://www.jaegertracing.io/) - 분산 트레이싱 플랫폼.
- [Zipkin](https://zipkin.io/) - 분산 트레이싱 시스템.
- [Tempo](https://grafana.com/oss/tempo/) - 대용량 분산 트레이싱 백엔드.
- [AWS X-Ray](https://aws.amazon.com/xray/) - AWS용 분산 트레이싱.
- [Google Cloud Trace](https://cloud.google.com/trace) - GCP용 분산 트레이싱.

### 로깅
- [Elastic Stack (ELK)](https://www.elastic.co/elastic-stack/) - 로그 검색, 분석 및 시각화.
- [Loki](https://grafana.com/oss/loki/) - Grafana의 로그 집계 시스템.
- [Fluentd](https://www.fluentd.org/) - 통합 로깅 계층.
- [Vector](https://vector.dev/) - 고성능 관측성(Observability) 데이터 파이프라인.
- [Fluent Bit](https://fluentbit.io/) - 빠르고 가벼운 로그 프로세서.

## 보안 및 규정 준수

### 보안 스캐닝
- [Snyk](https://snyk.io/) - 개발자 보안 플랫폼.
- [Aqua Security](https://www.aquasec.com/) - 클라우드 네이티브 보안 플랫폼.
- [Sysdig](https://sysdig.com/) - 보안 DevOps 플랫폼.
- [Twistlock/Prisma Cloud](https://www.paloaltonetworks.com/prisma/cloud) - 클라우드 보안 플랫폼.
- [Falco](https://falco.org/) - 컨테이너 및 Kubernetes를 위한 런타임 보안.

### 시크릿 관리
- [HashiCorp Vault](https://www.vaultproject.io/) - 시크릿 및 암호화 관리.
- [AWS Secrets Manager](https://aws.amazon.com/secrets-manager/) - AWS용 시크릿 관리.
- [Azure Key Vault](https://azure.microsoft.com/en-us/products/key-vault/) - Azure용 시크릿 관리.
- [Sealed Secrets](https://sealed-secrets.netlify.app/) - 봉인된 시크릿을 위한 Kubernetes 컨트롤러.
- [External Secrets Operator](https://external-secrets.io/) - 외부 시크릿 관리 시스템 통합.

### 규정 준수 도구
- [CloudQuery](https://www.cloudquery.io/) - 클라우드 자산 인벤토리.
- [Steampipe](https://steampipe.io/) - SQL을 사용한 클라우드 인프라 쿼리.
- [Cloud Custodian](https://cloudcustodian.io/) - 클라우드 보안 및 거버넌스를 위한 규칙 엔진.
- [Prowler](https://github.com/prowler-cloud/prowler) - AWS 및 Azure용 보안 평가 도구.

## 비용 관리

### 비용 최적화
- [Infracost](https://www.infracost.io/) - Terraform용 클라우드 비용 추정.
- [Kubecost](https://www.kubecost.com/) - Kubernetes 비용 모니터링 및 최적화.
- [CloudHealth](https://www.cloudhealthtech.com/) - 클라우드 관리 플랫폼.
- [Spot.io](https://spot.io/) - 클라우드 비용 최적화.
- [CAST AI](https://cast.ai/) - Kubernetes 비용 최적화 플랫폼.

### FinOps 도구
- [OpenCost](https://www.opencost.io/) - 오픈소스 Kubernetes 비용 모니터링.
- [Cloud Custodian FinOps](https://cloudcustodian.io/docs/) - 클라우드 거버넌스 및 비용 최적화.
- [Vantage](https://www.vantage.sh/) - 클라우드 비용 투명성 플랫폼.
- [CloudZero](https://www.cloudzero.com/) - 클라우드 비용 인텔리전스 플랫폼.

## 멀티클라우드 및 하이브리드

### 멀티클라우드 관리
- [Anthos](https://cloud.google.com/anthos) - 멀티클라우드 애플리케이션 플랫폼.
- [Azure Arc](https://azure.microsoft.com/en-us/services/azure-arc/) - 멀티클라우드 및 엣지 관리.
- [AWS Outposts](https://aws.amazon.com/outposts/) - 온프레미스 AWS 인프라.
- [Rancher](https://rancher.com/) - 멀티클러스터 Kubernetes 관리.
- [KubeStellar Console](https://github.com/kubestellar/console) - 실시간 관측성, GitOps 배포 워크플로, 엣지 및 클라우드 클러스터를 아우르는 160개 이상의 CNCF 에코시스템 통합 카드를 갖춘 CNCF Sandbox AI 기반 멀티클러스터 Kubernetes 대시보드.
- [VMware Tanzu](https://tanzu.vmware.com/) - 멀티클라우드 애플리케이션 플랫폼.

### 클라우드 추상화
- [Apache Libcloud](https://libcloud.apache.org/) - 클라우드 공급자용 Python 라이브러리.
- [Fog](https://github.com/fog/fog) - Ruby 클라우드 서비스 라이브러리.
- [Pkgcloud](https://github.com/pkgcloud/pkgcloud) - Node.js 클라우드 추상화 라이브러리.
- [Apache jclouds](https://jclouds.apache.org/) - Java 멀티클라우드 툴킷.

## 개발자 경험 도구

### 개발 환경
- [GitHub Codespaces](https://github.com/features/codespaces) - 클라우드 개발 환경.
- [Gitpod](https://www.gitpod.io/) - 클라우드 개발 환경.
- [DevPod](https://devpod.sh/) - 개발 환경용 클라이언트 전용 도구.
- [Coder](https://coder.com/) - 셀프 호스팅 클라우드 개발 환경.
- [Eclipse Che](https://www.eclipse.org/che/) - Kubernetes 네이티브 IDE.

### CLI 도구
- [GitHub CLI](https://cli.github.com/) - 명령줄에서 사용하는 GitHub.
- [kubectl](https://kubernetes.io/docs/reference/kubectl/) - Kubernetes 명령줄 도구.
- [k9s](https://k9scli.io/) - Kubernetes용 터미널 UI.
- [Lens](https://k8slens.dev/) - Kubernetes IDE.
- [Teleport](https://goteleport.com/) - 인프라에 대한 안전한 액세스.

### 로컬 개발
- [Tilt](https://tilt.dev/) - Kubernetes용 멀티 서비스 개발 환경.
- [Skaffold](https://skaffold.dev/) - Kubernetes로 빌드 및 배포하기 위한 워크플로.
- [Garden](https://garden.io/) - Kubernetes용 개발 오케스트레이터.
- [DevSpace](https://www.devspace.sh/) - Kubernetes용 개발자 도구.
- [Telepresence](https://www.telepresence.io/) - 원격 Kubernetes를 대상으로 하는 로컬 개발.

## 플랫폼 템플릿 & 블루프린트

### 참조 아키텍처
- [AWS Well-Architected Framework](https://aws.amazon.com/architecture/well-architected/) - 클라우드 아키텍처를 위한 모범 사례.
- [Azure Architecture Center](https://learn.microsoft.com/en-us/azure/architecture/) - Azure 참조 아키텍처.
- [Google Cloud Architecture Framework](https://cloud.google.com/architecture/framework) - GCP 모범 사례.
- [CNCF Cloud Native Trail Map](https://github.com/cncf/trailmap) - 클라우드 네이티브 도입 경로.

### 스타터 키트
- [Projen](https://projen.io/) - 최신 애플리케이션을 위한 프로젝트 생성기.
- [Yeoman](https://yeoman.io/) - 최신 웹 앱을 위한 스캐폴딩 도구.
- [Cookiecutter](https://cookiecutter.io/) - 모든 언어용 프로젝트 템플릿.
- [Backstage Software Templates](https://backstage.io/docs/features/software-templates/) - 서비스용 스캐폴딩.

### 플랫폼 예시
- [IDP Reference Architectures](https://internaldeveloperplatform.org/examples) - 참조 아키텍처 및 예시.
- [Kubernetes Examples](https://github.com/kubernetes/examples) - Kubernetes 애플리케이션 예시.
- [AWS CDK Examples](https://github.com/aws-samples/aws-cdk-examples) - CDK 코드 예시.
- [Terraform Examples](https://github.com/hashicorp/terraform-guides) - Terraform 패턴 및 사례.

## 시크릿 관리

플랫폼 인프라를 위한 안전한 시크릿 관리 및 암호화.

### 시크릿 저장소
- [HashiCorp Vault](https://www.vaultproject.io/) - 업계 표준 시크릿 관리.
- [AWS Secrets Manager](https://aws.amazon.com/secrets-manager/) - AWS 네이티브 시크릿 관리.
- [Google Secret Manager](https://cloud.google.com/secret-manager) - GCP 시크릿 관리.
- [Azure Key Vault](https://azure.microsoft.com/en-us/services/key-vault/) - Azure 시크릿 및 키 관리.
- [Doppler](https://www.doppler.com/) - 범용 시크릿 관리 플랫폼.

### Kubernetes Secrets
- [External Secrets Operator](https://external-secrets.io/) - 외부 시크릿을 Kubernetes와 동기화.
- [Sealed Secrets](https://sealed-secrets.netlify.app/) - Git 내 시크릿 암호화.
- [SOPS](https://github.com/getsops/sops) - Kubernetes용 암호화 파일 저장소.
- [Kubernetes External Secrets](https://github.com/external-secrets/kubernetes-external-secrets) - 외부 시크릿 관리 시스템 통합.

### Secret Scanning
- [GitGuardian](https://www.gitguardian.com/) - 코드 내 시크릿 탐지.
- [TruffleHog](https://github.com/trufflesecurity/trufflehog) - 유출된 자격 증명 검색.
- [detect-secrets](https://github.com/Yelp/detect-secrets) - 코드베이스에 시크릿이 포함되는 것을 방지.
- [gitleaks](https://github.com/gitleaks/gitleaks) - 시크릿 탐지를 위한 SAST 도구.

## Policy as Code

인프라, 보안 및 컴플라이언스를 위한 정책 정의 및 적용.

### Policy Engines
- [Open Policy Agent (OPA)](https://www.openpolicyagent.org/) - 범용 정책 엔진.
- [Kyverno](https://kyverno.io/) - Kubernetes 네이티브 정책 관리.
- [Checkov](https://www.checkov.io/) - IaC용 정적 코드 분석.
- [jsPolicy](https://www.jspolicy.com/) - JavaScript 기반 Kubernetes 어드미션 컨트롤.

### Security Policies
- [Falco](https://falco.org/) - 클라우드 네이티브 런타임 보안.
- [Polaris](https://www.fairwinds.com/polaris) - Kubernetes 모범 사례 검증.
- [Kubesec](https://kubesec.io/) - Kubernetes 보안 위험 분석.
- [conftest](https://www.conftest.dev/) - 구조화된 구성 데이터에 대한 테스트 작성.

### Compliance Tools
- [CloudQuery](https://www.cloudquery.io/) - 클라우드 자산 인벤토리 및 컴플라이언스.
- [Steampipe](https://steampipe.io/) - SQL로 클라우드 인프라 쿼리.
- [Prowler](https://github.com/prowler-cloud/prowler) - AWS/Azure/GCP 보안 평가.
- [ScoutSuite](https://github.com/nccgroup/ScoutSuite) - 멀티클라우드 보안 감사.

## Environment Management

개발, 스테이징 및 프로덕션 환경 관리를 위한 도구.

### Environment Provisioning
- [Terraform Cloud](https://www.terraform.io/cloud) - 협업 기반 인프라 프로비저닝.
- [Pulumi Service](https://www.pulumi.com/product/) - 인프라 프로비저닝 및 관리.
- [Crossplane](https://www.crossplane.io/) - Kubernetes 기반 인프라 프로비저닝.
- [AWS Control Tower](https://aws.amazon.com/controltower/) - 멀티 계정 AWS 환경 설정.

### 프리뷰 환경
- [Okteto](https://www.okteto.com/) - Kubernetes 개발 환경.
- [Garden](https://garden.io/) - 자동화된 Kubernetes 개발 워크플로.
- [Tilt](https://tilt.dev/) - 로컬 Kubernetes 개발.
- [DevSpace](https://devspace.sh/) - Kubernetes 개발 가속화.
- [Skaffold](https://skaffold.dev/) - Kubernetes를 위한 지속적 개발.

### 임시 환경
- [Shipyard](https://shipyard.build/) - 온디맨드 임시 환경.
- [Uffizzi](https://www.uffizzi.com/) - 임시 프리뷰 환경.
- [Release](https://releasehub.com/) - 서비스형 환경.
- [Namespace](https://namespace.so/) - 즉시 생성 가능한 클라우드 환경.

## 플랫폼 메트릭 및 분석

플랫폼 사용량, 성능, 개발자 경험 모니터링 및 분석.

### 플랫폼 관측성(Observability)
- [Grafana](https://grafana.com/) - 분석 및 모니터링.
- [Prometheus](https://prometheus.io/) - 메트릭 수집 및 알림.
- [Datadog](https://www.datadog.com/) - 풀스택 관측성(Observability).
- [New Relic](https://newrelic.com/) - 애플리케이션 성능 모니터링.
- [Middleware](https://middleware.io/) - AI SRE 에이전트를 갖춘 풀스택 관측성(Observability) 및 모니터링.


### 개발자 경험 메트릭
- [DORA Metrics](https://cloud.google.com/blog/products/devops-sre/using-the-four-keys-to-measure-your-devops-performance) - 네 가지 핵심 DevOps 메트릭.
- [Sleuth](https://www.sleuth.io/) - DORA 메트릭 추적.
- [LinearB](https://linearb.io/) - 엔지니어링 효과성 메트릭.
- [Haystack](https://www.usehaystack.io/) - 엔지니어링 생산성 분석.

### 비용 분석
- [Kubecost](https://www.kubecost.com/) - Kubernetes 비용 모니터링.
- [Infracost](https://www.infracost.io/) - IaC를 위한 클라우드 비용 추정.
- [OpenCost](https://www.opencost.io/) - 오픈소스 Kubernetes 비용 모니터링.
- [CloudHealth](https://www.cloudhealthtech.com/) - 멀티클라우드 비용 관리.

## DevOps의 AI 및 자동화

AI 및 머신러닝을 활용한 플랫폼 운영 자동화 및 개발자 경험 개선.

### AI 기반 운영
- [Datadog AI](https://www.datadog.com/product/ai) - AI 기반 모니터링 및 분석.
- [Dynatrace Davis](https://www.dynatrace.com/platform/artificial-intelligence/) - 자동 문제 감지를 위한 AI 엔진.
- [New Relic AI](https://newrelic.com/platform/applied-intelligence) - DevOps를 위한 응용 인텔리전스.
- [Splunk AI](https://www.splunk.com/en_us/solutions/artificial-intelligence.html) - IT 운영을 위한 머신러닝.

### 자동화 플랫폼
- [Ansible](https://www.ansible.com/) - IT 자동화 플랫폼.
- [ProPR](https://propr.dev/) - Docker 컨테이너 및 Git worktree로 격리된 코딩 에이전트를 통해 GitHub 이슈를 병렬로 실행한 후 검토용 풀 리퀘스트를 생성.
- [Terraform Cloud](https://cloud.hashicorp.com/products/terraform) - 서비스형 인프라 자동화.
- [Zapier for DevOps](https://zapier.com/) - 워크플로 자동화.
- [n8n](https://n8n.io/) - 워크플로 자동화 플랫폼.
- [SandBase Harness](https://github.com/sandbaseai/sandbase-harness) - 감사 가능한 세션, 샌드박스 실행, 승인 및 Docker/Kubernetes 기반 DevOps 워크플로를 위한 로컬 우선 에이전트 런타임 및 MCP 브리지.

### AIOps 도구
- [Moogsoft](https://www.moogsoft.com/) - AI 기반 관측성(Observability).
- [BigPanda](https://www.bigpanda.io/) - 이벤트 상관 분석 및 자동화.
- [PagerDuty AIOps](https://www.pagerduty.com/platform/aiops/) - 지능형 인시던트 관리.

## 멀티클라우드 관리

여러 클라우드 제공업체 전반에서 애플리케이션을 관리하기 위한 도구 및 플랫폼.

### 멀티클라우드 플랫폼
- [Crossplane](https://www.crossplane.io/) - 멀티클라우드를 위한 범용 컨트롤 플레인.
- [Pulumi](https://www.pulumi.com/) - 범용 Infrastructure as Code.
- [Terraform](https://www.terraform.io/) - 멀티클라우드 인프라 자동화.
- [CloudBolt](https://www.cloudbolt.io/) - 하이브리드 클라우드 관리 플랫폼.

### 클라우드 비용 관리
- [CloudZero](https://www.cloudzero.com/) - 클라우드 비용 인텔리전스.
- [Spot by NetApp](https://spot.io/) - 클라우드 인프라 최적화.
- [Harness Cloud Cost Management](https://www.harness.io/products/cloud-cost) - 자동화된 비용 최적화.
- [Apptio Cloudability](https://www.apptio.com/products/cloudability/) - 클라우드 재무 관리.

### 멀티클라우드 네트워킹
- [Aviatrix](https://aviatrix.com/) - 멀티클라우드 네트워크 플랫폼.
- [Alkira](https://www.alkira.com/) - 서비스형 클라우드 네트워킹.
- [Tigera Calico](https://www.tigera.io/) - 클라우드 네이티브 네트워킹 및 보안.

## 재해 복구 및 백업

강력한 백업 및 재해 복구 솔루션으로 비즈니스 연속성 확보.

### 백업 솔루션
- [Velero](https://velero.io/) - Kubernetes 백업 및 마이그레이션.
- [Kasten K10](https://www.kasten.io/) - Kubernetes 데이터 관리.
- [Veeam](https://www.veeam.com/) - 백업, 복구 및 데이터 관리.
- [Restic](https://restic.net/) - 빠르고 안전한 백업 프로그램.

### 재해 복구
- [Zerto](https://www.zerto.com/) - 클라우드 데이터 관리 및 보호.
- [VMware Site Recovery Manager](https://www.vmware.com/products/site-recovery-manager.html) - 재해 복구 자동화.
- [AWS Backup](https://aws.amazon.com/backup/) - AWS용 중앙 집중식 백업.
- [Azure Site Recovery](https://azure.microsoft.com/en-us/products/site-recovery/) - 서비스형 DR.

### 데이터 복제
- [Portworx](https://portworx.com/) - Kubernetes 데이터 플랫폼.
- [Longhorn](https://longhorn.io/) - 클라우드 네이티브 분산 스토리지.
- [Rook](https://rook.io/) - Kubernetes용 스토리지 오케스트레이션.

## 팀 협업 및 커뮤니케이션

팀 협업과 내부 개발자 커뮤니케이션 개선을 위한 도구.

### 개발자 포털
- [Spotify Backstage](https://backstage.io/) - 개발자 포털 구축을 위한 오픈 플랫폼.
- [Port](https://www.getport.io/) - 개발자 포털 빌더.
- [Cortex](https://www.cortex.io/) - 내부 개발자 포털 플랫폼.
- [OpsLevel](https://www.opslevel.com/) - 서비스 카탈로그 및 개발자 포털.

### 문서화 플랫폼
- [Docusaurus](https://docusaurus.io/) - 문서 웹사이트 생성기.
- [GitBook](https://www.gitbook.com/) - 문서 플랫폼.
- [ReadMe](https://readme.com/) - API 문서 및 개발자 허브.
- [MkDocs](https://www.mkdocs.org/) - 빠르고 간단한 정적 사이트 생성기.

### 팀 커뮤니케이션
- [Slack](https://slack.com/) - 팀 메시징 플랫폼.
- [Microsoft Teams](https://www.microsoft.com/en-us/microsoft-teams/group-chat-software) - 통합 커뮤니케이션 플랫폼.
- [Mattermost](https://mattermost.com/) - 오픈소스 팀 협업.
- [Discord](https://discord.com/) - 음성, 영상 및 텍스트 커뮤니케이션.

### 지식 관리
- [Notion](https://www.notion.so/) - 올인원 워크스페이스.
- [Confluence](https://www.atlassian.com/software/confluence) - 팀 협업 소프트웨어.
- [Coda](https://coda.io/) - 팀을 위한 올인원 문서.
- [Obsidian](https://obsidian.md/) - 로컬 마크다운 파일 기반 지식 베이스.

## 개발자 경험 도구

전문 도구로 개발자 생산성과 만족도를 향상.

### 로컬 개발
- [DevPod](https://devpod.sh/) - 오픈소스 개발 환경.
- [DevSpace](https://devspace.sh/) - 로컬 Kubernetes 개발.
- [Skaffold](https://skaffold.dev/) - Kubernetes용 지속적 개발.
- [Tilt](https://tilt.dev/) - 다중 서비스 개발 환경.

### 원격 개발
- [GitHub Codespaces](https://github.com/features/codespaces) - 클라우드 개발 환경.
- [Gitpod](https://www.gitpod.io/) - 클라우드 개발 환경.
- [Coder](https://coder.com/) - 셀프 호스팅 원격 개발.
- [Code-Server](https://github.com/coder/code-server) - 브라우저에서 사용하는 VS Code.

### 테스트 및 품질
- [Agent QA](https://github.com/vostride/agent-qa) - 웹, Android, iOS 애플리케이션의 자연어 기반 엔드투엔드 테스트를 위한 CLI 및 대시보드. 재사용 가능한 실행 메모리와 MCP 접근 지원(소스 공개, FSL-1.1-ALv2).
- [Testcontainers](https://www.testcontainers.org/) - 컨테이너를 활용한 통합 테스트.
- [LocalStack](https://localstack.cloud/) - 로컬 AWS 클라우드 스택.
- [k6](https://k6.io/) - 엔지니어링 팀을 위한 부하 테스트.
- [Cypress](https://www.cypress.io/) - 엔드투엔드 테스트 프레임워크.

## 학습 자료

### 강좌 및 자격증
- [Platform Engineering Academy](https://university.platformengineering.org/courses) - 포괄적인 플랫폼 엔지니어링 강좌.
- [CNCF Certifications](https://www.cncf.io/certification/) - 클라우드 네이티브 자격증.
- [AWS Certifications](https://aws.amazon.com/certification/) - AWS 클라우드 자격증.
- [DevOps Institute Training](https://www.devopsinstitute.com/certifications) - DevOps 자격증.

### 튜토리얼 및 실습
- [KillerCoda](https://killercoda.com/) - 실습형 클라우드 네이티브 시나리오.
- [Play with Kubernetes](https://killercoda.com/playgrounds/scenario/kubernetes) - KillerCoda의 Kubernetes 플레이그라운드.
- [Instruqt](https://instruqt.com/) - 실습형 가상 IT 랩.

### 팟캐스트
- [Platform Engineering Podcast](https://www.youtube.com/@PlatformEngineering/podcasts) - 플랫폼 엔지니어링 리더들의 인사이트.
- [Kubernetes Podcast](https://kubernetespodcast.com/) - 주간 뉴스 및 인터뷰.
- [DevOps Paradox](https://www.devopsparadox.com/) - DevOps 논의.
- [The POPCAST](https://popcast-d9f7b6dc.simplecast.com/) - 플랫폼 엔지니어링 스토리.

### YouTube 채널
- [Platform Engineering YouTube](https://www.youtube.com/@PlatformEngineering) - 비디오 튜토리얼 및 모범 사례.
- [CNCF](https://www.youtube.com/@cncf) - Cloud Native Computing Foundation.
- [DevOps Toolkit](https://www.youtube.com/@DevOpsToolkit) - Viktor Farcic의 DevOps 콘텐츠.
- [TechWorld with Nana](https://www.youtube.com/@TechWorldwithNana) - DevOps 튜토리얼.

### 뉴스레터
- [Platform Weekly](https://platformweekly.com/) - 플랫폼 엔지니어링 뉴스와 트렌드에 관한 주간 뉴스레터.

## 커뮤니티

### 조직
- [Platform Engineering Community](https://platformengineering.org/) - 글로벌 플랫폼 엔지니어링 커뮤니티.
- [Weave Intelligence](https://weaveintelligence.io/) - 플랫폼 엔지니어링 생태계를 다루는 리서치 및 애널리스트 기업.
- [CNCF (Cloud Native Computing Foundation)](https://www.cncf.io/) - 클라우드 네이티브 생태계.
- [DevOps Community Hub](https://www.devopsinstitute.com/community) - DevOps 커뮤니티 및 교육.
- [SRE Community](https://sre.google/) - 사이트 신뢰성 엔지니어링 커뮤니티.

### 컨퍼런스
- [PlatformCon](https://platformcon.com/) - 플랫폼 엔지니어링 컨퍼런스.
- [KubeCon + CloudNativeCon](https://www.cncf.io/kubecon-cloudnativecon-events/) - 클라우드 네이티브 컨퍼런스.
- [DevOps Enterprise Summit](https://events.itrevolution.com/) - 엔터프라이즈 DevOps 컨퍼런스.
- [SREcon](https://www.usenix.org/conferences/byname/srecon) - 사이트 신뢰성 엔지니어링 컨퍼런스.

### Slack 커뮤니티
- [Platform Engineering Slack](https://platformengineering.org/slack-rd) - 플랫폼 엔지니어링 Slack 커뮤니티 참여.
- [Kubernetes Slack](https://kubernetes.slack.com/) - Kubernetes 커뮤니티.
- [DevOps Chat](https://devopschat.co/) - DevOps 전문가 커뮤니티.
- [SRE Community Slack](https://sre-community.slack.com/) - SRE 논의.

### 포럼 및 토론
- [r/platformengineering](https://www.reddit.com/r/platformengineering/) - 플랫폼 엔지니어링 서브레딧.
- [r/devops](https://www.reddit.com/r/devops/) - DevOps 서브레딧.
- [Stack Overflow DevOps](https://stackoverflow.com/questions/tagged/devops) - DevOps 관련 Q&A.
- [DevOps.com](https://devops.com/) - DevOps 뉴스 및 기사.
