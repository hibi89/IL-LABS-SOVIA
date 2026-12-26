# STATUS — IL-LABS-SOVIA

**[검토 시간 분석 1.3 실행 파일](examples/IL-LABS-ML-1.3.html)** · [사용법](docs/ML-STUDIO.md) · [드문 조합 연구](docs/ML-LOCAL-SUPPORT.md) · [접수 대조](docs/ML-RECEIPTS.md) · [오차 검증](docs/ML-STUDIO-EVIDENCE.md) · [SOVIA 이력 대조](docs/ML-FEEDBACK.md)

ML15–20 · 2026-12-26 UTC. 결과 도착 시점 기준의 감시, 회귀와 트리의 시간순 비교, 오프라인 화면, 단건·묶음 분석, 누락 경고를 구현했다. 합성 실험에서 정상 시나리오 두 종류만 모델을 제시했다. 1.2의 접수 누락 모의에서 별도 접수 목록이 있으면 누락 두 조건을 각각 60/60회 감지했다. 양쪽에 함께 빠지면 0/60회였다. 1.3에서는 선택 기간을 추가로 살펴보는 방법을 [내장 실험에서만](docs/ML-LOCAL-SUPPORT.md) 적용했다. 실측 경제성과 QE 독립 검토는 미확인이다. 배포는 보류한다.

> **2026-12-26 · [ML11–14 독립 실행판](docs/ML-STANDALONE.md) · [공통 JSON과 후속 검증](docs/ML-EXCHANGE.md)**
> 검토 시간만 파일로 교환한다. 합성 기간 비교와 입력 변화로 감지할 수 없는 지연 시험을 완료했다. QE 공동 실행과 실측 검증은 NOT_RUN이다.

> **[ML05–10 · 검토 시간과 기한 초과 분석](docs/ML-OPS.md)** · Python 3.11에서 `python -m sovia_ml examples/ops/review.json` 실행. 합성 데모만 검증했고 BOA는 기존 규칙을 유지합니다. 아래 ML01–04는 주간 분석과 기존 예제입니다.

## 2026-12-25 · feature/sovia-ml

ML01–04 모듈 구현과 로컬 단위·HTTP 검사 완료. 공통 플랫폼 P1 전체 UNASSESSED. P2, CI, 실서비스 통합 및 독립 감사 NOT_RUN. 판매·운영·출품 HOLD. 기존 NOT_STARTED 표시는 부트스트랩 시점 기록이다.

## 이전 기록

Bootstrap documents exist. P1 implementation: NOT_STARTED / UNASSESSED.
P2 verification: NOT_RUN / UNASSESSED. Production and commercial GO: HOLD.
Request: il-labs-sovia-20261224; pinned canonical SHA: f371043c4aae1ff48c9484f89463dc0c3848a804.


## 2026-12-24 KST

[공개 제품 설계](README.md)를 기록했다. BOA와 데이터 게이트웨이는 기획 단계이며 제품 구현과 운영 검증은 시작하지 않았다.

[8계층 설계](docs/PLATFORM.md)와 [단계별 검증 계획](docs/ROADMAP.md)을 보강했다. [사전 합성 실험](docs/RESEARCH.md)은 설계 참고용이며 P1·P2 진행 상태는 그대로다.
