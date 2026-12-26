# HANDOFF — IL-LABS-SOVIA

**[ML 연구 중단 사유 · 실험 기록 · 재개 절차](docs/ml-research-2026/README.md)** · 독자 예측 엔진의 개발을 중단했다. 기존 1.3과 SOVIA 연동은 유지한다.

**[검토 시간 분석 1.3 실행 파일](examples/IL-LABS-ML-1.3.html)** · [개발팀 확인 기록](docs/ML-130-REVIEW.md) · [사용법](docs/ML-STUDIO.md) · [드문 조합 연구](docs/ML-LOCAL-SUPPORT.md) · [접수 대조](docs/ML-RECEIPTS.md) · [오차 검증](docs/ML-STUDIO-EVIDENCE.md) · [SOVIA 이력 대조](docs/ML-FEEDBACK.md)

### 2026-12-26 UTC · 검토 시간 분석 1.3.0

- SOVIA 작업 브랜치는 feature/sovia-ml, 기준 main은 32bc245cf5ff81a951504eca2dd2994ac44f0502다. 독립판은 로컬 feature/review-studio의 03efdeb3eec76da30787246ce311009acd88e05a다. 호환 사본과 실행 파일은 [28d2bac](https://github.com/hibi89/IL-LABS-SOVIA/tree/28d2bac62cd596134ee815bcbcbcbbdf1e62e7a7)에 저장했다. [Windows 로컬 오류 응답 수정](docs/ML-BRIDGE-RECOVERY.md)은 ddd44e0abc166ce02e4d877f2fdb87eb2d4ac4bc에서 확인할 수 있다.
- HTML 하나를 받아 열고 **예제 · 드문 조합**을 선택한다. 슬라이더를 움직이면 보통 업무와 드문 업무의 비중에 따라 참고값과 지연 가정이 달라진다. 실험값은 기본 합계와 내보낸 파일에 넣지 않는다. 자기 파일 분석에는 추가 조건을 활성화하지 않는다.
- 160개 합성 이력의 새 100건씩에서 선형 113 → 137묶음, 상호 작용 113 → 143묶음을 실험으로 비교할 수 있었다. 두 경우를 합쳐 115,200개 입력 조건에서 보류 건수와 추가 비교 대상 및 값을 대조했다. 입력에는 단서가 없고 소요 시간만 8분 늘면 새 조건 대부분을 5분 넘게 과소 추정했다. [고정한 기준과 수치](docs/ML-LOCAL-SUPPORT.md)를 보존했다.
- 처음 두 명령은 `python -m unittest discover`, `python -m benchmarks.verify`다. 이어서 [화면과 두 실행 경로의 회귀](docs/ML-STUDIO.md#개발자-재현), `python -m benchmarks.support_verify --all`로 범위를 확인한다. 별도 표본과 결과 목록이 있으면 [예측 전달 대조](docs/ML-FEEDBACK.md)부터 한다. 기존 단건 전달은 ops-1을 유지한다.
- 다음에는 독립적으로 확인되는 새 접수 기간의 실제 도착 지연·원천 누락과 기준 복귀 비용을 비교한다. 실측 자료 사용 권한, 독립 검토, 비용 단가와 운영 성능을 확보하기 전까지 자동 승격은 없다. 실측·QE 공동 실행·운영 배포는 NOT_RUN이다. 이전판으로 돌아갈 때는 [1.2](examples/IL-LABS-ML-1.2.html)를 쓴다.

### 이전 기록 · 1.2

독립 실행판 1.2.0의 로컬 소스는 feature/review-studio의 a276e2251e5909668865c786d5a296fda76e3620이다. 작업 브랜치 feature/sovia-ml의 이전 판본 d2c146a685006692642eba23b8d9631f9e0fd4af와 1.1 HTML을 보존했다. 새 HTML의 SHA-256은 `50c5c1fccdf27df569499ac87413951cce17d081b7ab5b955405a4dc1c9b4ae9`다.

- [접수 목록 시험](docs/ML-RECEIPTS.md)과 [명령줄 예](docs/ML-STUDIO.md)에서 대조를 재현한다. 8열과 10열을 별도 파일로 대조해 사건 누락·추가·내용 차이가 있으면 학습 전에 중지한다. 제출한 파일 두 개에서 똑같이 빠진 업무는 구분하지 못한다.
- 교환 계약은 기존 ops-1을 유지한다. 접수 대조 요약은 로컬 파일 상태이며 QE가 제공하는 별도 검증의 대용으로 쓰지 않는다. 실측, 공동 검토와 운영 도입은 NOT_RUN이다.
- 다음 검토는 보통 구성의 100건 묶음 중 근접한 학습 사례 부족으로 표시하지 못한 경우다. 기존 결과 29/40을 기준으로 잡고, 추가 표본에서 확인하기 전에는 범위를 넓히지 않는다.

### 이전 기록 · 1.1

ML15–20 · 2026-12-26 UTC. 작업 브랜치는 feature/sovia-ml, 기준 main은 32bc245cf5ff81a951504eca2dd2994ac44f0502이다. 독립 소스는 별도 로컬 저장소 feature/review-studio의 3fa7a79118f6132aeb9b7f22682c076afe714284이다. 이 작업 브랜치에는 검증한 소스의 호환 사본과 단일 HTML을 둔다. 독립판의 실행에는 플랫폼 저장소가 필요 없다.

먼저 [검증 기록](docs/ML-STUDIO-EVIDENCE.md)에서 이전에 놓친 급변과 선택적 누락을 확인한다. 이후 [운영 대조](docs/ML-FEEDBACK.md)의 예측 수신 목록과 확정 자료를 별도로 준비한다. 단건 및 새 이력의 모델을 혼용하지 않는다. 기본 건수 환산은 완료 이력 평균을 유지한다. 조건이 있는 합계에서는 보통 구성 40묶음 중 각각 11묶음을 보류했다. 지원 사례가 부족한 조합을 함부로 채우지 않는다.

다음 우선순위는 접수 원장 자체에서 빠진 업무와 최근 미도착 결과를 구분할 수 있는지 점검하는 것이다. 형식이 맞아도 수집 대상에서 통째로 빠진 사건은 알 수 없다. 공동 계약 확정 전에는 합성 자료와 로컬 교환만 쓴다. QE 공동 검토·실측·비용·운영 연결은 NOT_RUN이다. 이전 ML11–14 기록은 아래에 보존한다.

> **2026-12-26 · [ML11–14 독립 실행판](docs/ML-STANDALONE.md) · [공통 JSON과 후속 검증](docs/ML-EXCHANGE.md)**
> 검토 시간만 파일로 교환한다. 합성 기간 비교와 입력 변화로 감지할 수 없는 지연 시험을 완료했다. QE 공동 실행과 실측 검증은 NOT_RUN이다.

기준 main 32bc245, ML 모델 b14125f, 계획 94bd41c와 4b81e9c. 다음 작업은 지연 도착한 확정 결과를 이용해 오차 악화와 미결 편향을 함께 감시하는 실험이다. 공통 파일 합의 전에는 로컬 교환만 유지한다. 독립판과 호환 사본의 변경은 별도 검수한다.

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
