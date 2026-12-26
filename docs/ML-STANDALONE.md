# IL LABS ML · 독립 실행판 1.3.0

[검토 시간 분석 사용법](ML-STUDIO.md) · [합성 실험과 실패 사례](ML-STUDIO-EVIDENCE.md) · [드문 업무를 따로 확인한 결과](ML-LOCAL-SUPPORT.md)

인터넷 없이 쓰는 화면은 `python studio_web.py IL-LABS-ML-1.3.html`로 만든 파일 하나를 엽니다. 명령줄에서는 아래 빌드 후 `python -I -S ml-1.3.0.pyz review --example linear`로 시작합니다. 검토 업무의 유형과 수량을 바꿔 보거나 결과가 늦어지는 예제를 선택해 보세요. 최신 분석은 연구용이며 기존 1.0.0의 단건 요청 형식은 그대로 지원합니다.

Python 3.11에서 단건 검토 시간, 정책별 추가 검토량, 승인 대기 위험과 주간 수요를 로컬에서 비교한다. 합성 예제와 연구용 예측이며 자동 승인이나 업무 실행 기능은 없다. 별도 계정이나 QE, SOVIA 서비스, 외부 패키지가 필요 없다.

```sh
python standalone.py ml-1.3.0.pyz
python -I -S ml-1.3.0.pyz --version
python -I -S ml-1.3.0.pyz examples/ops/review.json
python -I -S ml-1.3.0.pyz examples/ops/nebius.json
python -I -S ml-1.3.0.pyz examples/ops/boa.json
python -I -S ml-1.3.0.pyz examples/twin.json
```

이미 pyz가 있다면 빌드 단계를 생략한다. 파일을 원하는 작업 폴더에 복사하고 JSON 경로 또는 표준 입력(-)을 넘긴다. 검토 시간의 baseline은 유형별 기준, candidate는 분 단위 후보이며 reason이 있으면 보류다. review의 첫 금액이 기준이고 delta_minutes가 증감이다. 승인 대기 위험은 기준 플래그와 별도 실험 점수다. 주간 수요 기본값은 최근 4주 평균이다. 실제 개인 식별자·고객 이력·비밀은 예제와 저장소에 넣지 않는다.

## 버전과 회귀

독립 실행판 버전, ops-1 모델, 요청 규격 sovia.ops/1 및 sovia.review/1은 별도로 관리한다. 빌드는 핵심·이력 분석 모듈 14개와 CLI 진입점만 묶는다. 읽기 어댑터·서버·시험 자료를 포함하지 않는다. 파일을 덮어쓰지 않으므로 새 판본은 새 경로에 만든다. 실패 시 해당 판본 사용을 멈추고 검증된 이전 파일과 동일 예제를 사용한다. 검증판이 없으면 기존 업무 기준을 유지한다.

소스에서 `python -m unittest discover`와 `python -m benchmarks.verify`로 회귀를 확인한다. 후속 실험은 `python -m benchmarks.later`, 입력 변화 없이 처리 시간만 바꾸는 한계 시험은 `python -m benchmarks.hidden_shift`다. 합성 자료만 사용한다. 독립 제품은 시간 예측·보류 품질·현장별 검증을 자체 지표로 개선한다. QE 탐색 순위는 별도 과제다.

연동이 필요한 경우 [SOVIA 작업 브랜치의 공통 파일 안내](https://github.com/hibi89/IL-LABS-SOVIA/blob/feature/sovia-ml/docs/ML-EXCHANGE.md)를 사용한다. 기존 CSV AutoML 제품과 QE 저장소는 각자의 릴리스와 검사 절차를 유지한다.
