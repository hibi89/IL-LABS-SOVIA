# 로컬 백엔드의 오류 응답 전달 확인

2026-12-26 UTC · Windows, Python 3.11, 로컬 127.0.0.1 전용. 독립판 기준 a276e2251e5909668865c786d5a296fda76e3620, 연동 사본 기준 3cdce7dc49e6f7d1f0cf624e7b8e978192265626이다.

GitHub에서 복원한 사본의 전체 검사 중 Origin이 들어간 요청을 403으로 거절할 때 클라이언트가 응답을 읽기 전에 연결 종료 오류가 났다. 세 번 재실행은 통과했지만 같은 로컬 검사 30회 중 7회에 연결 오류가 재현되었다. 응답 내용 검사를 생략하거나 자동 재시도하지 않았다.

기존 구현은 큰 요청을 거절할 때만 남은 일부 본문을 버리고 종료했다. 이 동작을 경로, 출처, 형식 등 다른 조기 거절에도 적용했다. 상태와 오류를 먼저 보내고, 본문 길이를 신뢰할 수 있는 경우에 한해 최대 131,072바이트를 합계 0.2초 예산 안에서 읽어 버린다. 잘못된 길이, 미지정 길이와 길이를 결정할 수 없는 전송에는 이 처리를 하지 않는다. 65,536바이트 입력 한도, 로컬 연결 기준과 기존 경로를 유지한다. 거절한 본문은 예측기에 전달하거나 기록하지 않는다.

수정 후 같은 검사에서 독립 사본 30회, 연동 사본 30회가 통과했다. 연동 사본에서 추가로 연속 100회를 확인했다. 타이밍에 따라 달라질 수 있는 로컬 관찰 결과다. 임의 크기, 임의 지연, 다른 OS에서 응답 전달을 보장하지 않는다. 별도 시험은 조기 응답 순서, 길이 불명 처리, 읽기 총량과 종료 시각을 확인한다. 단일 HTML과 독립 pyz에 로컬 서버가 포함되지 않으므로 실행 파일은 그대로다.

```sh
python -m unittest tests.test_early_response tests.test_engine.Contract.test_loopback
python -c "from unittest import TestSuite,TextTestRunner; from tests.test_engine import Contract; r=TextTestRunner(verbosity=0).run(TestSuite(Contract('test_loopback') for _ in range(30))); raise SystemExit(int(not r.wasSuccessful()))"
```
