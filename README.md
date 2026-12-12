# hr-plugin

인사 데이터 엑셀로 **기준일 이후 90일 이내 자발적 퇴사 위험**을 직원·팀별 상/중/하로 나누고, 그 결과를 브라우저 대시보드로 보여 주는 HR 플러그인입니다. 점수는 퇴사 확률이 아니라 HR이 먼저 확인할 순서이며, 결과물에는 이름·사번을 넣지 않습니다.

| 스킬 | 언제 쓰나 |
|---|---|
| `hr-risk` | 매월 초 인사 데이터 엑셀(직원 현황·근태·평가 이력)을 넣고 퇴직 위험을 분석할 때. 결과 엑셀, 3줄 요약 보고서, 판단 근거를 만듭니다 |
| `make-dashboard` (`make_dashboard` 폴더) | hr-risk 결과 엑셀로 HR 전용 `dashboard.html`과 조직장 공유용 `dashboard_share.html`을 만들 때 |

## 설치

```
/plugin marketplace add C:\dev\thecircle\hr-plugin
/plugin install hr-plugin@hr-team
```

## 재현성 검사

합성 데이터로 hr-risk → make_dashboard 전체를 처음부터 3번 실행해, 결과 엑셀·요약·매핑·대시보드 2개가 바이트 단위로 같은지 확인합니다. `--gap 61`을 주면 실행 사이에 분이 바뀝니다. 다른 PC에서 대시보드까지 같게 만들려면 `make_dashboard/config/memo_salt.txt`를 같은 파일로 맞춥니다.

```
python tests/check_repro.py --gap 61
```
