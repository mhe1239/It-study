# awesome-devops-platform 한국어 번역 현황

기준일: 2026-12-23 · 대상: `tysoncung/awesome-devops-platform`

## 현황
- 번역 완료: 문서 3개 (`README.ko.md`, `CONTRIBUTING.ko.md`, `CODE_OF_CONDUCT.ko.md`), 청크 16개
- 검증(`scripts/03_verify.py`): 통과 16 / 실패 0 (2026-12-23 재실행)
- 산출물 위치: `awesome-devops-platform-ko/output/`

## 파이프라인
`01_split.py` → `02_translate.py` → `03_verify.py` → `04_merge.py` (상태는 `work/manifest.json`로 추적, 재실행 시 `done` 청크 스킵)

## 참고
- 검증기는 오탐을 줄이도록 완화됨 (커밋 `dad8428`)
- 작업 지시 원문: `../note/awesome-devops-platform-ko-handoff.md`
