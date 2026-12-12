# make_dashboard 변경 이력

## 0.1.1 (2026-12-12)
- 재현성: 화면의 "생성" 시각(`datetime.now()`)을 결과 파일 지문(SHA-256 앞 12자리)으로 바꿈. hr-risk 0.1.2의 `hr_risk_core.py`·`xlsx_io.py`를 다시 복사. hr-risk → 대시보드 전체를 3번 돌려도 모든 산출물이 같다(`tests/check_repro.py --gap 61`).
- `config/memo_salt.txt`는 설치마다 무작위라 PC가 다르면 `dashboard.html`이 달라진다(메모 키 보호용). HR PC끼리 같은 파일을 복사해 쓰도록 SKILL.md에 명시.
- 화면: 직원 표는 점수 순 위 10명만 먼저 보이고 나머지는 「나머지 n명 펼치기」로 연다. 80명이 한 번에 펼쳐져 조직·추이 패널이 밀리던 문제.
- SKILL.md: 지침 1~4단계(입력 확인 → 실행 → 화면 규칙 → 확인), 하지 말아야 할 것(10개, 이유 포함), 문제 해결(원인·해결), 참고 파일로 재구성. description에 쓰지 않는 경우 추가. 화면 구성·폴더 구성은 `references/screen.md`로. 토큰 2,356 → 1,623(o200k_base, −31%).
- 점수·등급 계산은 바꾸지 않았다.

## 0.1.0 (2026-12-11)
- 최초 구현. DASHBOARD_PLAN.md v0.1 기준.
- 입력: hr-risk 결과 엑셀(필수), 원본 인사데이터·가명키 매핑(선택).
- 출력: dashboard.html(HR 전용, 이름 마스킹), dashboard_share.html(조직 단위만).
- hr-risk 0.1.1의 hr_risk.py / xlsx_io.py / rules.json 사본을 포함(지표 정의 일치, 매핑 검증용).
- 자동 점검: 전체 이름·사번 0건, 공유본 개인 데이터 0건, 외부 리소스 참조 0건. 실패 시 생성 파일 삭제(종료 코드 3).
