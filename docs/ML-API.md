# sovia.ml/1 · 로컬 인터페이스

> **[ML05–10 · 검토 시간과 기한 초과 분석](ML-OPS.md)** · Python 3.11에서 `python -m sovia_ml examples/ops/review.json` 실행. 합성 데모만 검증했고 BOA는 기존 규칙을 유지합니다. 아래 ML01–04는 주간 분석과 기존 예제입니다.

[팀별 시작점](ML-START.md) · [실행 예제](../examples/) · [Python 구현](../sovia_ml/adapters.py)

Python 3.11, 표준 라이브러리. 작업 디렉터리는 저장소 루트입니다. 실행마다 입력을 다시 계산하며 학습 상태를 저장하지 않습니다.

## Python과 CLI

```python
import json
from pathlib import Path
from sovia_ml import Invalid, analyze

request = json.loads(Path("examples/cognizant.json").read_bytes())
try:
    result = analyze(request)
except Invalid as error:
    print(str(error))
else:
    print(result["known_distinct"]["base"])   # 76
    outlook = result["outlook"]
    if outlook["status"] == "estimated":
        print(outlook["forecast"])           # 120
```

```sh
python -m sovia_ml examples/nebius.json
python -m sovia_ml -
```

마지막 명령은 stdin에서 JSON 한 개와 EOF를 기다립니다. 출력은 JSON이며 정상 및 이력 부족은 종료값 0, 잘못된 데이터와 파일은 2입니다. 테스트는 저장소 루트에서 `python -m unittest discover -v`를 사용합니다.

## 로컬 백엔드 HTTP

[Windows 오류 응답 재현과 수정 기록](ML-BRIDGE-RECOVERY.md)에서 거절 처리와 확인 범위를 볼 수 있습니다. HTML 및 단독 실행 파일은 서버를 시작하지 않습니다.

첫 터미널에서 `python -m sovia_ml.server`를 실행합니다. 두 번째 터미널에서 아래 명령 중 하나를 실행하세요.

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8765/v1/analyze' -Method Post -ContentType 'application/json' -InFile 'examples/cognizant.json' | ConvertTo-Json -Depth 10
```

```sh
curl -sS -H "Content-Type: application/json" --data-binary @examples/nebius.json http://127.0.0.1:8765/v1/analyze
```

[백엔드 호출 예제](../examples/client.py)는 서버를 켠 후 `python examples/client.py cognizant`로 실행합니다. 정상 응답은 estimated와 120, 서버가 꺼지면 unavailable입니다. 실제 통합에서는 read_current에 현재 화면의 사건과 버전을 다시 읽는 함수를 전달하세요. stale, unavailable, insufficient_history에서는 직전 추정치를 지웁니다. [실패 시나리오 테스트](../tests/test_client.py)를 참고하세요.

단일 로컬 개발 프로세스 전용입니다. 브라우저에서 직접 요청하지 말고 팀 백엔드에서 호출하세요. Origin이 있거나 Host가 127.0.0.1과 해당 포트가 아니면 거부합니다. 인증, TLS, 사용자 분리, 동시 처리, 운영 장애 복구는 제공하지 않습니다. 인터넷에 노출하지 마세요. Ctrl+C로 종료합니다.

## 공통 요청

|키|규격|
|---|---|
|schema|고정 문자열 sovia.ml/1|
|case_id|가명 사건 ID. 각 ID, namespace와 시나리오 이름은 영문, 숫자, 밑줄, 하이픈 1~64자|
|revision|1 이상 정수. 같은 건의 입력이나 가정이 바뀔 때마다 증가|
|profile|cognizant, nebius, machine-age, twilio, arbitrum, traceback, twin 중 하나|
|target_week|예측할 주의 월요일 YYYY-MM-DD, 1970~2100년|
|data.history|0~104개의 {"week":"2026-12-14","value":10} 형태. 가장 오래된 월요일부터 목표 직전 주까지 빠짐없이 입력. 같은 단위의 완료된 주간 수량만 사용|

모든 객체는 명시된 필드만 허용합니다. 수량, 금액, 용량은 기본 0~10억의 정수입니다. 문자열 숫자, true, 음수, 소수, 결측치는 거절합니다. 기록이 없으면 빈 배열을 보내세요. 데이터가 누락된 주를 0으로 메우지 마세요. 날짜는 업무 현지 시간 기준으로 호출자가 확정합니다.

### data.history 외의 필드

- **cognizant** — namespace, quantity(1 이상), base의 A와 B, alternatives(1~16개). 각 대안은 고유 id와 C를 포함합니다. base는 예약된 이름입니다. 범위는 양 끝을 포함한 [시작, 끝]이며 1 이상입니다. C만 null이 허용되며 미확인으로 남습니다. 각각의 C는 A와 B에 별도로 더합니다. 호출자가 동일 창고 및 상품의 단위 ID임을 검증해야 합니다. namespace 필드는 출처 진위를 증명하지 않습니다.
- **nebius** — purchases(1~500개)는 고유 id, amount(원), state(closed 또는 pending). thresholds는 서로 다른 양의 정수 2~8개이며 첫 값이 현행입니다. minutes_per_review는 1~1440분, review_capacity는 주당 현행 처리 건수입니다. 이력에는 현재 규정에서 주별 검토 대상이 된 건수를 넣습니다.
- **그 외** — capacities에 비교할 이름과 주간 용량을 1~16개 넣습니다. 예를 들어 {"current":12,"additional":20}입니다. 각 프로필의 단위는 [팀별 표](ML-START.md)를 따릅니다. 서로 다른 지표를 한 이력에 합산하지 마세요.

## 응답과 실패 처리

case_id, revision, profile, schema, target_week가 그대로 돌아오며 advisory_only는 항상 true입니다. metric은 단위입니다. 공급에는 known_distinct, requested, evidence_gap, missing_c, namespace가 붙습니다. 정책에는 replay, pending, minutes_assumed가 붙습니다. replay는 각 기준액 threshold, 대상 matched, 건수 reviews, 현행 대비 delta_minutes를 포함합니다.

|outlook 필드|해석|
|---|---|
|status|estimated 또는 insufficient_history. 후자는 required=28과 received만 추가. 규칙 계산은 유지|
|forecast, model|다음 한 주의 수량 추정과 실제 적용 방식 mean4. 소수값을 발주 수량으로 사용하지 않음|
|challenger|자동 후보의 model, forecast, applied=false. 기본값과 같을 수 있음|
|selection_mae|선택 기간의 모델별 평균 절대 오차. 작을수록 좋음|
|residuals|기본 모델의 뒤쪽 8주 실제값에서 해당 시점 예측을 뺀 값|
|anomaly|마지막 완료 주 observed, 이전 12주 median 및 mad, threshold, flag. 원인이나 부정행위 판정은 별도|
|scenarios|id, capacity, point_gap, exceedances, samples, mean_excess. 점 예측 초과분과 과거 오차를 적용한 초과 빈도·평균 초과량|

exceedances=6, samples=8이면 ‘과거 오차를 적용한 8건 중 6건 초과’로 표시합니다. 품절 확률 75%로 해석할 근거는 없습니다. 예측과 이상 표시가 같은 기간의 관측치를 일부 공유합니다.

잘못된 요청에는 error 코드가 나옵니다. CLI와 HTTP는 UTF-8, 65,536바이트까지 받습니다. 중복 키를 거부합니다. Python 직접 호출에서는 이미 파싱한 dict를 받으므로 바이트 제한과 중복 키 검사는 호출자 몫입니다.

|HTTP|예|처리|
|---|---|---|
|200|estimated, insufficient_history|상태를 먼저 분기하고 이력이 부족하면 수치 숨김|
|400, 413, 415|invalid_json, payload_too_large, json_required|전송 형식과 크기 수정|
|403, 404|local_backend_only, unknown_route|호출 위치와 경로 확인|
|422|duplicate_key, invalid_integer, invalid_week, noncontiguous_or_future_history, duplicate_purchase, invalid_range, unexpected_or_missing_fields|원본을 보존하고 잘못된 입력부터 수정|

연결 실패나 타임아웃이면 분석 불가로 표시합니다. 직전 숫자를 새 사건에 재사용하거나 실행 도구를 자동으로 재호출하지 마세요. [테스트](../tests/test_engine.py)에 실제 로컬 소켓 호출이 포함됩니다.
