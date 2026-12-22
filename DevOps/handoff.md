# Claude Code Handoff: `tysoncung/awesome-devops-platform` 한국어 번역 하네스

## 1. 목표
- 대상 레포지토리: `https://github.com/tysoncung/awesome-devops-platform`
- 산출물: 원본의 마크다운 구조·링크·배지·코드 블록·도구명은 100% 보존하고, 설명 텍스트만 자연스러운 한국어로 번역한 `README.ko.md` 및 하위 `*.md` 파일들(존재하는 경우)
- 실행 방식: **Claude Code는 코디네이터(하네스) 역할만 수행**하고, 실제 파일 분할·번역·검증 파이프라인을 스크립트와 서브태스크로 자동화해 끝까지 완료한다.

---

## 2. 디렉터리 및 하네스 구조
현재 작업 디렉터리에 아래 구조로 세팅하고 진행한다.

```text
awesome-devops-platform-ko/
├─ repo/                  # 원본 clone (수정 금지, read-only 기준본)
├─ work/
│  ├─ manifest.json       # 번역 대상 마크다운 파일 및 청크 목록/상태 추적
│  ├─ chunks/             # 헤더(#, ##, ###) 단위로 분할된 원본 청크
│  ├─ translated/         # DeepSeek V4.1 Flash로 번역 완료된 청크
│  └─ glossary.md         # 용어 통일 사전 (원문 유지/병기 규칙)
├─ scripts/
│  ├─ 01_split.py         # 마크다운을 섹션 단위로 분할 + manifest.json 생성
│  ├─ 02_translate.py     # API 호출 번역 (재시도, 체크포인트, thinking 비활성화)
│  ├─ 03_verify.py        # 링크/코드블록/백틱/줄 수/누락 자동 검증
│  └─ 04_merge.py         # 검증 통과 청크를 최종 파일로 병합
└─ output/
   └─ README.ko.md        # 최종 병합 산출물 (및 하위 문서 동일 경로)
```

---

## 3. 번역 모델 및 API 호출 규칙
- 모델: DeepSeek V4.1 Flash (`deepseek-chat` 또는 사용 중인 OpenAI 호환 엔드포인트의 `DeepSeek-V4.1-Flash-1214`)
- 환경변수: `DEEPSEEK_API_KEY`, `DEEPSEEK_BASE_URL` (없으면 실행 전 나에게 1회 확인)
- 호출 옵션:
  - `temperature`: `0.1` (번역 일관성 유지)
  - `thinking` 비활성화 또는 `reasoning_effort: "low"` (불필요한 사고 토큰·지연·출력 잘림 방지)
  - 실패 시 지수 백오프로 최대 3회 재시도하고, 성공한 청크는 `manifest.json`에 `"status": "done"`으로 기록해 재실행 시 스킵(체크포인트 지원)

---

## 4. 번역 품질 및 보존 규칙 (`glossary.md` 및 시스템 프롬프트에 반영)
1. **절대 건드리지 말 것 (100% 원문 유지)**
   - 모든 URL, 이미지/배지 링크(`![...](...)`, `[...](https://...)`)
   - HTML 태그, 앵커, 마크다운 표 구분선, 코드 블록(`` ``` ``) 및 인라인 코드(`` ` ``)
   - 도구·프로젝트·클라우드 서비스 고유명사 (`Terraform`, `OpenTofu`, `Pulumi`, `Ansible`, `Kubernetes`, `K3s`, `ArgoCD`, `Argo Rollouts`, `Flagger`, `Prometheus`, `Grafana`, `Loki`, `Tilt`, `Skaffold`, `AWS`, `Azure`, `GCP` 등)
   - 리스트 항목의 `[도구명](URL)`에서 **도구명은 영어 원문 그대로 유지**하고, 뒤따르는 설명 문장만 한국어로 번역
2. **핵심 기술 용어 표기 규칙**
   - `Provisioning` → 프로비저닝
   - `Observability` → 관측성(Observability)
   - `Canary Deployment` → 카나리 배포
   - `GitOps` / `IaC` / `CI/CD` / `SRE` / `Service Mesh` → 원문 유지(필요 시 첫 등장에만 괄호로 한글 병기)
3. **문체**
   - 명사형·간결한 기술 문서 톤 사용 (예: `~을 위한 오픈소스 도구입니다` 대신 `~을 위한 오픈소스 도구` 또는 깔끔한 해요/합쇼체로 한 가지 톤 통일)

---

## 5. 자동 검증 기준 (`scripts/03_verify.py`)
각 번역 청크는 병합 전에 아래 4가지를 자동 통과해야 한다.
1. **URL 일치율 100%:** 원본 청크의 모든 `http://`, `https://` URL 목록과 번역본의 URL 목록이 정확히 일치하는가?
2. **코드 펜스(`` ``` ``) 개수 일치:** 원본과 번역본의 코드 블록 여닫기 쌍 개수가 동일한가?
3. **마크다운 구조 보존:** 리스트 마커(`-`, `*`) 개수 및 헤더 레벨(`#`, `##`, `###`) 개수가 동일한가?
4. **미번역/잘림 감지:** 빈 응답, 중간 끊김, 원본 영어 문장이 그대로 통째로 남은 라인이 없는가?

검증 실패한 청크는 `"status": "failed"`로 표시하고 에러 사유를 출력한 뒤, 해당 청크만 **자동으로 1회 재번역 → 재검증**한다. 2회 연속 실패 시에만 `work/failed_report.md`에 기록하고 나에게 보고한다.

---

## 6. 실행 지시 (Claude Code 행동 규칙)
1. 먼저 `git clone https://github.com/tysoncung/awesome-devops-platform repo`를 실행해 대상 마크다운 파일 목록을 파악한다.
2. `work/glossary.md`와 `scripts/01_split.py` ~ `04_merge.py`를 작성한다.
3. 전체 실행 전, **샘플 청크 2개만 먼저 번역·검증**해서 결과 품질과 포맷 보존 여부를 확인한 뒤 전체 청크를 병렬(`asyncio` 또는 `ThreadPoolExecutor`, 동시성 4~6)로 처리한다.
4. 모든 청크가 `verify`를 통과하면 `04_merge.py`로 `output/README.ko.md`를 생성하고, 최종 요약(총 파일 수, 총 청크 수, 검증 통과/재시도/실패 건수, 산출물 경로)만 간결하게 보고한다.

## 7. 컨텍스트 절약 및 세션 관리 규칙 (필수)
- **파일 본문 직접 로드 금지:** `repo/README.md`, `work/chunks/*`, `work/translated/*`, `output/README.ko.md`의 전체 내용을 `Read`하거나 `cat`하지 마라.
- **스크립트 stdout 최소화:** `01_split.py`, `02_translate.py`, `03_verify.py`, `04_merge.py`는 각 청크 본문을 출력하지 말고 진행 건수, 성공/실패 카운트, 실패 청크 ID 및 사유 1줄만 출력한다.
- **샘플 검증 제한:** 샘플 2개 품질 확인 시에도 파일당 상위 30줄만 확인한다.
- **재실행/이어하기:** 세션이 길어지거나 컨텍스트가 50%를 넘기면, 현재 상태를 `work/manifest.json`에만 남긴 뒤 `/clear` 후 `"work/manifest.json 기준으로 미완료·실패 청크만 이어서 처리해"`라고 지시받을 수 있도록 멱등(idempotent)하게 구현한다.