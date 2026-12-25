# SOVIA ML · 검토 업무를 얼마나 더 맡게 될까?

**팀 개발용 로컬 모듈.** Nebius는 규정 변경에 따른 검토 시간, BOA는 기한 초과 위험을 기존 기준과 함께 비교한다. 합성 예시만 공개한다. 실제 승인·지급·실행과 연결하지 않는다. [채택 계획](ML-PLAN-v2.md) · [원 설계](ML-ANALYSIS.md) · [전체 수치](ML-RESULTS.json) · [기존 주간 분석](ML-START.md)

## 1. 3분 데모

Python 3.11 표준 라이브러리만 사용한다. ZIP을 풀었다면 프로젝트 루트에서 세 번째 줄부터 실행한다.

```sh
git clone --branch feature/sovia-ml --single-branch https://github.com/hibi89/IL-LABS-SOVIA.git sovia-ops
cd sovia-ops
python -m sovia_ml examples/ops/review.json
python -m sovia_ml examples/ops/nebius.json
python -m sovia_ml examples/ops/boa.json
```

첫 예제는 같은 거래 3건에 금액 기준을 바꿔 적용한다. 기준액 이상인 건만 센다. 첫 행이 현재 정책이다.

|검토 기준|건수|건당 5분|유형별 중앙값 합계|모델 합계|모델이 예상한 추가 시간|
|---:|---:|---:|---:|---:|---:|
|100만|1|5분|13분|14.09분|0분|
|75만|2|10분|26분|30.54분|16.46분|
|50만|3|15분|39분|49.37분|35.29분|

금액 단위는 팀에서 통일한다. 35.29분은 합성 거래에서 늘어날 것으로 추정한 작업량이다. 실제 절감 시간, 처리 완료 시각, 규정 변경 추천으로 해석하지 않는다.

## 2. 백엔드 연결

```python
import json
from pathlib import Path
from sovia_ml import advise, current, review_impact

r = json.loads(Path("examples/ops/boa.json").read_bytes())
result = advise(r)
if current(result, r["case"], r["now"]):
    print(result["baseline"], result["candidate"], result["reason"])
print(review_impact(json.loads(Path("examples/ops/review.json").read_bytes()))["comparisons"])
```

- 필요하면 별도 터미널에서 `python -m sovia_ml.server` 실행. 서버 측에서만 127.0.0.1:8765로 application/json POST. 단건은 `/v2/advise`, 정책 비교는 `/v2/review`. [기존 계약](ML-API.md)은 `/v1/analyze` 그대로다. 65,536바이트 한도이며 초과 413, 입력 계약 위반 422, 잘못된 JSON 400. 인터넷에 노출하지 않는다.
- 요청의 schema는 단건 sovia.ops/1, 비교 sovia.review/1. version은 ops-1, enabled는 불리언, now는 UTC 초 정수. scope와 각 행에 org, policy, source(synthetic 또는 observed), task가 일치해야 한다. 다른 범위의 이력은 무시한다. 호출자가 인증·접근 제어와 허용 필드 추출을 수행해야 한다. 별칭만 쓰고 원문·실명·연락처·인증 정보는 금지한다. 로컬 HTTP는 합성 데모 전용이다.
- case에는 case_id, group(같은 사건·재시도의 공통 별칭), revision(1 이상), kind, at(관측 시각 UTC 초) 및 아래 수치가 필요하다. 별칭은 영문·숫자·밑줄·하이픈 1~64자. 수치는 0~100만 정수, 누락은 null. 입력 변경마다 revision을 올린다.
- nebius는 lines(항목 수), exceptions(예외 수). machine-age는 queue(대기 건수), remaining_minutes(남은 분). training은 최대 4,096행이며 같은 구조에 outcome(소요 분 또는 기한 초과 1·시간 내 0), available_at(결과가 도착한 UTC 초)을 더한다. 미결은 둘 다 null. 학습은 관측 전 도착한 각 그룹 최초 행만 사용한다. 요청마다 다시 학습하며 저장하지 않는다.
- 비교는 case 대신 cases에 {case, amount}를 넣는다. 동일 시점의 중복 없는 확정 거래 1~512건, thresholds는 서로 다른 양의 정수 2~8개다. amount는 모델 입력에서 제외한다. minutes.shadow는 후보가 없으면 기준을 대신 합산하며 fallback에 사유별 건수가 남는다. delta_minutes는 첫 기준 대비 증감이다.
- 단건 baseline은 검토 분(유형별 5건 미만은 5분) 또는 남은 분 ≤ 5 × 대기 수의 0/1 표시다. candidate는 검토 분 또는 0~1 상대 위험 점수다. 검증된 확률이나 경보 임계값으로 사용하지 않는다. reason이 있으면 후보가 null이다. 기준도 null이면 수치를 숨긴다.
- 표시 직전에 최신 상태와 시계로 current를 다시 호출한다. 배치는 scope·관측 시각·snapshots의 ID와 revision·기준 목록 전부를 원 요청 및 최신 화면과 대조한다. 900초 만료, 정책·입력 변경, 예측 중단, 오류 발생 시 기존 요약도 제거한다. enabled=false는 재학습을 건너뛴다. 모든 결과는 advisory_only=true, deployment=hold다. 기록이 40건 미만이거나 분류별 5건 미만, 기존 그룹, 새로운 유형, 누락, 학습 최솟값~최댓값 이탈, 모델 장애 시 기준으로 복귀한다. 범위 내 분포 변화는 별도 감시가 필요하다.

## 3. 재현 및 채택 판단

```sh
python -m unittest discover -v
python -m benchmarks.verify
python -m benchmarks.operations
python -m benchmarks.guard
```

verify는 시간 측정값을 빼고 28개 실험을 저장된 결과와 대조한다. fixtures 모듈은 공개 예제 재생성용이다. 생성식 자체가 선형 및 로지스틱 관계를 담고 있어 이 모델에 유리하다. 두 초기 시드 각각 500개 사건을 시간순으로 나누고 경계 묶음 2개씩 격리했다. 마지막 100건 중 미결은 오차 계산에서 제외했다.

|합성 평가|완료 / 미결|기준|후보|판정|
|---|---:|---|---|---|
|RuleLens 76|96 / 4|5분 고정 MAE 9.94분, 유형별 4.38분|절대편차 회귀 1.49분|모의 통과|
|RuleLens 2027|93 / 7|9.78분, 4.74분|1.33분|모의 통과|
|BOA 76|94 / 6|누락 9, 오경보 2|누락 1, 오경보 10|보류|
|BOA 2027|92 / 8|누락 14, 오경보 4|누락 2, 오경보 25|보류|

RuleLens의 유형별 기준 대비 건당 오차 감소 95% 재표집 구간은 각각 2.28~3.55분, 2.66~4.21분이다. 좌표별 가중 중앙값을 반복하는 근사 회귀를 쓴다. 단건 오차 개선이 집계 오차 개선을 보장하지 않는다.

BOA 추가 검증은 사전 고정한 새 시드 20개에 조정 구간 오경보 제한을 적용했다. 3회는 기존 규칙을 선택했다. 평가 1,857건에서 누락 262→192건, 오경보 47→60건. 시드별 평균 가상 손실 감소 0.1059점(95% 구간 0.0623~0.1489)에도 5회 위험 한도 위반으로 **기존 규칙 유지**. 새 시드도 같은 생성기를 사용했다.

TRACEBACK은 상위 10개 합성 사건 중 확인된 양성 4→8개, 2→9개, TWIN은 3→6개, 4→9개다. 미결도 슬롯을 소모한다. 과거 전체를 모아 비교한 모의 순서이며 실시간 대기열이나 실제 QE 순서에 대한 검증은 없다. 두 업무는 오프라인 전용이다. Cognizant·Twilio·Arbitrum은 기존 증거 대조와 승인 경계를 유지한다.

한 번의 로컬 측정에서 초기 8개 모델 학습은 약 50~327ms, 학습 뒤 건당 평균 점수 계산은 0.052~0.080ms였다. HTTP 왕복과 요청별 재학습을 포함한 서비스 지연은 별도다. 실제 비용과 순편익은 미확인이다.

기존 주간 판매 자료도 재검사했다. [v1 비교](ML-EVALUATION.md)의 영국 표본에서 최근접 이웃을 선택한 22회는 4주 평균보다 절대 오차가 평균 54.56개 컸다. 주별 판매 표본에서 4주 전 값을 선택한 404회도 0.416개 악화됐다. 두 자료 모두 전환한 세 방식별 평균이 모두 악화되어 4주 평균을 유지한다. 이 결과로 업무 시간이나 기한 초과 성능을 추정할 수 없다.

## 다음 인수

팀별 데이터 담당자가 독립 검증용 기간과 업무 비용·허용 오경보를 먼저 고정한다. 승인된 환경 내부에서만 집계하고 실제 작업 시간과 미결·지연 결과를 확인한다. 운영 변경 없이 기준과 비교한 뒤 조직별 실익 하한, 실패 복귀와 독립 감사까지 검토한다. 현재 실데이터 운영 평가·플랫폼 통합·독립 감사는 NOT_RUN이다.
