# HANDOFF — IL-LABS-SOVIA

> **[ML05–10 · 검토 시간과 기한 초과 분석](docs/ML-OPS.md)** · Python 3.11에서 `python -m sovia_ml examples/ops/review.json` 실행. 합성 데모만 검증했고 BOA는 기존 규칙을 유지합니다. 아래 ML01–04는 주간 분석과 기존 예제입니다.

구현 기준 4e01abe, feature/sovia-ml. 다음 검증은 독립 기간의 실제 검토 분과 미결 자료 확보부터 시작한다. docs/ML-PLAN-v2.md의 채택 조건을 고정하고 python -m benchmarks.verify로 합성 결과부터 대조한다.

## 2026-12-25 · feature/sovia-ml

이 브랜치는 [팀별 인계](docs/ML-START.md)부터 확인한다. feature/sovia-ml의 커밋을 고정하고 팀별 어댑터는 각 프로젝트에서 개발한다. 공통 사건 ID와 revision을 확인하고 미확인 근거는 유지한다. 사용자 요청은 공통 분석 모듈 및 문서 공개 범위다. 기존 부트스트랩 시점의 기록은 아래에 보존한다.

## 이전 기록

State: P0_BOOTSTRAPPED. Product code: NOT_STARTED. P2: NOT_RUN.
Request: il-labs-sovia-20261224. Central pinned policy SHA: f371043c4aae1ff48c9484f89463dc0c3848a804.
Assigned SWUs/REQs: UNASSIGNED. Allowed paths: UNASSIGNED.
Next: import owner-approved final blueprint, allocate independent module scope, fix API contracts and actual acceptance tests. No product implementation was performed by this bootstrap.


## 2026-12-24 KST

[플랫폼](docs/PLATFORM.md), [BOA](docs/BOA.md), [데이터 게이트웨이](docs/DATA-GATEWAY.md), [로드맵](docs/ROADMAP.md)을 먼저 확인한다. 다음 작업 후보는 합성 데이터로 관제 화면의 과제를 검증하는 것이다.

다음 시연은 [로드맵 1단계](docs/ROADMAP.md)의 합성 주문 대조다. [업무 결과 사례](docs/OUTCOMES.md) O01–O03과 O08을 화면 과제로 사용한다. 실제 연동 없이 관제 목록과 BOA에서 같은 근거를 찾는지 확인한다.
