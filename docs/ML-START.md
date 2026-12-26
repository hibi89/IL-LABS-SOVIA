# SOVIA ML · 해커톤 개발팀 시작점

[검토 시간 분석 1.2](../examples/IL-LABS-ML-1.2.html) · [PC 사용법](ML-STUDIO.md) · [기존 예측 대조](ML-FEEDBACK.md)

Python 없이 설명할 때는 위 HTML을 내려받아 열고 **일반 검토 → 업무 조건 설정 → 처리 지연 → 접수 불일치** 순으로 확인하세요. 600건의 합성 자료로 계산합니다. 공통 API를 붙이는 팀은 아래 예제를 유지하세요.

> **[ML05–10 · 검토 시간과 기한 초과 분석](ML-OPS.md)** · Python 3.11에서 `python -m sovia_ml examples/ops/review.json` 실행. 합성 데모만 검증했고 BOA는 기존 규칙을 유지합니다. 아래 ML01–04는 주간 분석과 기존 예제입니다.

**먼저 자기 팀의 JSON 한 개를 실행하세요.** 이 브랜치에서 공통 분석기를 실행하고 예제에 맞춰 각 팀 백엔드에서 읽기 전용 어댑터를 작성하면 됩니다. 대회용 서비스 연결, 실제 데이터 연계, 제출과 운영 승인은 포함되어 있지 않습니다.

**English quick start** — Run the commands below with Python 3.11. Use synthetic counts only. The service produces advisory estimates and deterministic replays. All seven profiles work offline. The five operations profiles accept weekly aggregates only. No external connector, execution or approval is provided. Check the event's eligibility rules before reusing any code or fixtures.

## 1. 새 폴더에서 시작

Python 3.11 표준 라이브러리만 사용합니다. 별도 설치, API 키와 계정이 필요 없습니다. Windows에서 python 명령이 없다면 py -3.11로 바꾸세요.

```sh
git clone --branch feature/sovia-ml --single-branch https://github.com/hibi89/IL-LABS-SOVIA.git sovia-ml-demo
cd sovia-ml-demo
git rev-parse HEAD
python -m unittest discover -v
python -m sovia_ml.demo
python -m sovia_ml examples/cognizant.json
```

테스트가 OK이고 첫 번째 예시에 known_distinct.base 76, evidence_gap.base 24, outlook.forecast 120이 보이면 시작할 수 있습니다. 팀별로 사용한 커밋을 기록하세요. main에는 이 코드가 아직 없습니다.

|팀 / 입력 예제|연동할 지점|처음 보여 줄 결과|각 팀이 맡을 일|
|---|---|---|---|
|[Cognizant](../examples/cognizant.json) · [설계](https://github.com/hibi89/Cognizant-Open-Agentic-Web-2027)|출처 대조 후 공급 후보를 바꾸는 순간|100개 요청, 중복 제거 후 76개, 다음 주 예상 부족 44개|사이트별 증거 수집, 동일 재고 식별자 검증, 공급 유효 기간과 화면 연결|
|[Nebius](../examples/nebius.json) · [RuleLens](https://github.com/hibi89/Nebius-AI-Builder-2027)|결재 기준 초안을 선택할 때|기준별 1·2·3건, 추가 검토 0·5·10분|규정 조항 추출과 검토, 실제 처리 시간 수집, 충돌 설명|
|[Machine Age](../examples/machine-age.json) · [BOA](https://github.com/hibi89/Machine-Age-2027)|ORBIT의 다음 주 검토 대기 패널|주간 검토 대기량과 두 처리 용량의 차이|승인 대기 사건의 주별 집계, 사건 ID와 원인 화면 연결|
|[Twilio](../examples/twilio.json) · [음성 정정](https://github.com/hibi89/Twilio-Voice-AI-Hackathon-2027)|통화 종료 후 운영 통계|정정이 있던 통화 수와 확인 인력의 처리 용량 비교|음성 인식, 마지막 발화 재확인, 재연결 시 최신 버전 보전|
|[Arbitrum](../examples/arbitrum.json) · [지급 변경](https://github.com/hibi89/Arbitrum-Robinhood-Buildathon-2027)|지급 검토 대기열|배분 검토 건수와 예상 초과분|승인한 지급 대상과 버전의 실제 대조, 지급 허용 규칙|
|[Sentry](../examples/traceback.json) · [TRACEBACK](https://github.com/hibi89/SOVIA-TRACEBACK)|모호한 재시도 추적을 주별로 집계한 뒤|최근 34건, 직전 12주 중앙값 12.5건, 이상 표시|실제 추적과 원장 비교, 중복 발생 확정, 재시도 제어|
|[Fly.io](../examples/twin.json) · [TWIN](https://github.com/hibi89/SOVIA-TWIN)|격리하여 시험한 뒤 실패 이력 화면|실패 재현 건수와 다음 주 검토 여력 비교|동일 주문의 수정 전후 재현과 회귀 검증, 사용자의 최종 선택|

위 두 업무별 어댑터에는 규칙 계산이 포함됩니다. 나머지 다섯 예제는 운영량을 예측하는 공통 함수에 서로 다른 지표를 넣습니다. 개별 통화의 오인식 확률, 송금 상대의 신뢰도, 코드 변경의 성공 확률을 산출하지 않습니다. 주별 기록이 없으면 집계 예측을 생략해도 각 작품의 핵심 기능은 계속 동작해야 합니다.

## 2. 화면에 넣을 숫자 두 개를 구별하세요

### Cognizant · 약속 검증과 수요 예측

[기존 사례](https://github.com/hibi89/Cognizant-Open-Agentic-Web-2027/blob/main/docs/case-100.json)의 v1.A와 v1.B를 data.base에, alternatives를 data.alternatives에, quantity를 data.quantity에 옮깁니다. 기대 정답과 단가는 전달하지 않습니다. 공급처 A는 1~60, B는 37~76을 제시했습니다. 37~60은 두 번 등장합니다. 서로 다른 창고의 번호체계를 그대로 합치면 안 됩니다.

|추가 근거|확인된 합집합|요청 100개에서 모자라는 수량|예측 120개에서 모자라는 수량|
|---|---:|---:|---:|
|A와 B|76|24|44|
|C가 구두로만 약속|76|24|44|
|C가 73~96을 제시|96|4|24|
|C가 77~100을 제시|100|0|20|

요청 수량이 충족되어도 다음 주 수요에는 부족할 수 있습니다. **24개는 현재 증거의 부족분, 44개는 가정한 수요에 대한 부족분**입니다. 예제는 기존 재고와 추가 입고를 따로 더하지 않습니다. 공급 약속이 입고됐다고 확정하지 마세요. v2의 새 배분과 승인 유효성은 원래 시스템에서 다시 대조하세요.

### Nebius · 같은 거래로 규정만 변경

마감한 거래 499,999원, 500,000원, 750,000원, 1,000,000원에 ‘기준 이상’ 규칙을 적용합니다. 미결 P5는 pending에 남습니다. 100만 원에서 50만 원으로 기준을 낮추면 두 건이 늘어납니다. 건당 5분을 가정한 추가 10분입니다. matched의 거래 ID를 눌러 담당 시스템의 근거 조항을 보여 주세요. outlook은 현행 규정의 주별 검토량만 사용합니다. 대안별 미래 업무량은 해당 규정으로 과거 매주를 재계산한 별도 이력이 필요합니다.

## 3. 복사해서 개발 채팅에 전달할 작업 지시

> 담당 대회의 GitHub 설계와 공식 규칙을 먼저 확인한다. IL-LABS-SOVIA의 feature/sovia-ml 브랜치에서 docs/ML-START.md와 docs/ML-API.md를 읽는다. 허용되는 범위에서 담당 프로필의 예제로 시작해 별도 작업 브랜치에 어댑터를 구현한다. 공통 저장소와 다른 팀 코드는 변경하지 않는다. 원본 업무 기능을 독립 실행 가능하게 유지한다. 성공, 이력 부족, 잘못된 입력, 오래된 revision, API 중단을 검증한다. 결과는 비교용 정보로만 표시한다. 사용한 커밋, 변경 파일, 재현 명령, 실제 결과, 남은 외부 의존성을 인계한다.

- 기존 코드 재사용, 행사 기간, 중복 출품과 공개 제한은 팀별로 확인하세요. 허용 여부가 불명확하면 제출 코드와 분리하고 규칙상 허용되는 작업만 진행하세요.
- 앱은 동일 case_id와 최신 revision, profile, target_week인 응답만 표시합니다. 응답을 기다리다 사용자가 수량을 정정하면 이전 결과를 버립니다. 숫자가 없으면 ‘자료 부족’ 또는 ‘분석 불가’를 표시하세요. 실패 값을 0으로 바꾸지 마세요.
- 결과에서 주문, 재전송, 지급이나 승인을 호출하지 마세요. 권한과 실제 완료 판정은 기존 [결과 대조](OUTCOMES.md) 규칙을 따릅니다. 원문 통화, 개별 고객 자료, 토큰과 실제 거래 내역은 공개 예제와 로그에 넣지 마세요.

[API와 오류 처리](ML-API.md) · [성능 측정과 한계](ML-EVALUATION.md) · [REQ·SWU 범위](ML-SCOPE.md)
