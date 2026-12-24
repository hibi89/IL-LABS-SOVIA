# AX 조사에서 설계로

[제품 개요](../README.md) · [로드맵](ROADMAP.md) · [결과 대조](OUTCOMES.md)

공개 자료 92건을 검토한 연구에서 아래 설계와 직접 관련된 예시를 추렸습니다. 문서 수는 기업 수가 아닙니다. 공급사 설명과 연구 결과를 참고했으며 제품별 성능 비교나 시장 점유율 조사는 수행하지 않았습니다.

|공개 자료|참고한 범위|SOVIA에서 검증할 가설|
|---|---|---|
|[ServiceNow](https://newsroom.servicenow.com/press-releases/details/2026/ServiceNow-expands-AI-Control-Tower-to-discover-observe-govern-secure-and-measure-AI-deployed-across-any-system-in-the-enterprise/)|AI 자산 발견과 관찰·통제·가치 측정|에이전트 수보다 미해결 업무 손실을 첫 화면에 둔다|
|[Dynatrace](https://docs.dynatrace.com/latest/observe/business-flow/set-up-business-flow)|업무 이벤트로 단계 완료를 정의|업무별 완료 조건과 초과 시간을 등록|
|[Microsoft Purview](https://learn.microsoft.com/en-us/purview/dlp-simulation-mode-learn)|DLP 정책을 모의 실행|정상 차단과 금지 누락을 나눠 측정|
|[Temporal Replay](https://docs.temporal.io/develop/python/best-practices/testing-suite)|기록 재생으로 워크플로 호환성 검사|새 설계로 과거 실패를 재현|
|[Oracle](https://docs.oracle.com/en/cloud/saas/procurement/25d/oapro/match-approval-level-options.html)|주문·수령·청구 일치 조건|반품 시점과 취소에 따른 예외를 시험|
|[Replit Monitoring Agent](https://replit.com/blog/replit-monitoring-agent)|운영 오류 조사·수정 검증·자동 게시 기능 소개|다른 플랫폼까지 이어지는 업무 결과에 집중|
|[Datadog](https://docs.datadoghq.com/getting_started/synthetics/browser_test/)|브라우저 업무 경로 합성 시험|주문 접수부터 시험 원장까지 확인|
|[τ-bench](https://arxiv.org/abs/2406.12045)|반복 시 일관성 측정|같은 과제를 여러 번 모두 맞춘 비율 산출|
|[Schneider Electric](https://www.se.com/us/en/product-range/65972-ecostruxure-it-expert/)|전력·냉각·UPS 상태 관찰|시설 이벤트와 업무 영향의 시간대 대조|
|[NVIDIA DCGM](https://docs.nvidia.com/datacenter/cloud-native/gpu-telemetry/latest/dcgm-exporter.html)|GPU 지표 수집|사용률과 대기열 비교, 전력은 계측 가능 시에만|
|[한국 · 종근당](https://www.lgcns.com/kr/moa/customer-story/detail.agentic-ai-apqr-2610-5)|품질 검토에 정형 데이터와 제조 기록 결합|보고서 수치에서 원자료로 이동|
|[싱가포르 · DBS](https://www.dbs.com/newsroom/DBS_empowers_its_Customer_Service_Officers_with_Gen_AI_powered_virtual_assistant_to_reduce_toil_and_enhance_customer_experience)|상담원 지원 도구 도입 계획|통화 약속과 처리 결과 연결|
|[미국 · Canon USA](https://www.uipath.com/resources/automation-case-studies/canon-leverages-ai-for-document-processing/)|복잡한 공급자 청구서 처리|양식별 예외와 검토 시간 집계|

## 먼저 검증할 고객 가치

하나의 앱에서 발견해 고칠 수 있는 문제는 기존 도구로 해결할 수 있습니다. 여러 시스템이 연관된 업무에서 **승인한 내용과 실제 반영 기록을 잇는 데 드는 시간**을 줄일 수 있는지 검증합니다. 기존 도구를 설정해 같은 결과를 더 쉽게 얻는 환경에는 기존 도구 연결을 우선합니다.

- 기한이 지난 업무 전체를 분모로 확인 완료율과 보류율을 함께 계산합니다. 보류를 숨겨 성과를 높이지 않습니다.
- 완료로 표시한 표본을 독립 대조하고 거짓 완료 건수, 검토한 건수, 미검토 건수를 공개합니다.
- 모델·호스팅·관측·수동 대응·재처리 비용을 중복 없이 합쳐 확인 완료 건수로 나눕니다. 완료가 없으면 미산정으로 둡니다.
- 기존 방식과 같은 난이도의 사례에서 조사 시간, 잘못된 조치와 연결 준비 시간을 비교합니다. 잠재 손실을 실제 절감액으로 계산하지 않습니다.

## 사전 합성 실험의 범위

설계 전 가정한 판정 규칙을 비교했습니다. 원장 상태 6종(일치, 누락, 중복, 동액 대상 변경, 다른 요청의 성공, 조회 불가)에 응답 2종(200, 시간 초과), 종료 이벤트 전달 4종(정상, 역순, 중복, 누락)을 조합했습니다. 기대값은 일치만 완료, 조회 불가는 보류, 나머지는 조사입니다.

|판정에 사용한 정보|기대 일치|거짓 완료|기타 불일치|
|---|---:|---:|---:|
|응답 200 여부|20|20|8|
|종료 이벤트 존재 여부|14|30|4|
|원장 단일 반영·내용 일치·원 요청 연결 여부|48|0|0|

마지막 규칙만 원장 정보를 추가로 받았으며 이벤트 순서는 판정에 사용하지 않았습니다. 독립적인 원장 상태는 6종입니다. 같은 작성자가 기대값과 규칙을 정했고 정상적인 분할 입고나 지연은 모델링하지 않았습니다. 이 표는 추가 증거의 가치를 시험하기 위한 예시이며 실제 SOVIA 구현, 경쟁 제품 평가, 독립 인수시험의 결과로 사용할 수 없습니다.
