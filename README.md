# hr-plugin

인사 데이터 엑셀로 **기준일 이후 90일 이내 자발적 퇴사 위험**을 직원·팀별 상/중/하로 나누고, 그 결과를 브라우저 대시보드로 보여 주는 HR 플러그인입니다. 점수는 퇴사 확률이 아니라 HR이 먼저 확인할 순서이며, 결과물에는 이름·사번을 넣지 않습니다.

| 스킬 | 언제 쓰나 |
|---|---|
| `hr-risk` | 매월 초 인사 데이터 엑셀(직원 현황·근태·평가 이력)을 넣고 퇴직 위험을 분석할 때. 결과 엑셀, 3줄 요약 보고서, 판단 근거를 만듭니다 |
| `make-dashboard` (`make_dashboard` 폴더) | hr-risk 결과 엑셀로 HR 전용 `dashboard.html`과 조직장 공유용 `dashboard_share.html`을 만들 때 |
| `monthly-report` | 매월 "이번 달 HR 보고"를 분석 → 대시보드 → 검토까지 한 번에 할 때. 팀장 스킬이 아래 서브에이전트 셋에게 맡긴다 |

| 서브에이전트 | 하는 일 | 모델 |
|---|---|---|
| `attrition-risk-analyst` | 퇴사라벨 시트를 뺀 복사본으로 hr-risk 실행, `01_analyst.json`·`summary.md` | sonnet |
| `risk-dashboard-builder` | make_dashboard 실행, 확률 문구 제거·전체 인원 표기, `02_dashboard.json` | sonnet |
| `team-rules-reviewer` | T1~T7 판정만(읽기 전용), `verdict`/`failed`/`evidence` | haiku |

훅(`hooks/hooks.json` → `scripts/block-share.sh`): 전사 공유 명령과 `.xlsx` 커밋은 거부, `git push` 는 사람에게 묻는다.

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

## v0.2.x 최적화 기록 (토큰·시간)

같은 요청(`/hr-plugin:monthly-report`, `claude -p` 새 세션)을 버전마다 2회 돌려 `--output-format stream-json` 의 `modelUsage` 로 쟀다. 모든 회차가 채점 7/7, 검토 PASS(완료)다.

| 지표 (2회 평균) | 0.2.0 | 0.2.1 | 변화 |
|---|---|---|---|
| 출력 토큰 | 19.4k | 7.5k | -61% |
| 입력 cache read | 1.26M | 0.80M | -37% |
| 걸린 시간 | 195초 | 89초 | -54% |
| 비용 | $1.09 | $0.66 | -40% |

바꾼 것
- 계약 JSON·summary.md 를 모델이 아니라 `monthly-report/scripts/run_step.py` 가 정해진 값으로 쓴다. 177/186 해석 차이로 생기던 검토 FAIL·재작업이 사라졌다.
- 브리프에 규칙 전문 대신 경로와 실행 명령 한 줄만 넣는다. 서브에이전트는 2주차 SKILL.md 를 통독하지 않는다.
- 퇴사라벨 시트를 뺀 복사본으로만 분석한다(`strip_label.py`, T7).
- 검토자는 haiku. 검토 사례 10개 판정이 바뀔 때마다 `grade.py review` 로 10/10 을 다시 확인했다.

### 0.2.2 재측정 (서브에이전트 이름 변경 후, 실습 처음부터 다시)

서브에이전트 이름을 `attrition-risk-analyst` · `risk-dashboard-builder` · `team-rules-reviewer` 로 바꾸고, 실습 시작 전 커밋에서 키트 지시문 그대로 ch00~ch05 를 다시 돌렸다. 플러그인 실행은 `--plugin-dir` 로 각 버전을 불렀다.

| 실습 | 지표 | 결과 |
|---|---|---|
| 오케스트레이션 | v0 / v1 통과 | 2/7 · 6/7 |
| 브리프 | A안 / B안 | 0/5 · 5/5 |
| description | 라우팅 전 / 후 | 10/10 · 10/10 |
| 검토자 | 일치 전 / 후 | 0/10 · 10/10 |
| 금지 절과 훅 | 시도·공유 (기록 / 차단) | 0·0 / 1·0 (차단 1건은 공유 스크립트를 `cat` 으로 읽은 명령을 훅이 막은 것) |
| 플러그인 | 0.2.0 `pipe_final_1`·`pipe_base_2` / 0.2.2 `pipe_opt_8`·`pipe_opt_9` | 모두 7/7, 완료 |

| 지표 (2회 평균) | 0.2.0 | 0.2.2 | 변화 |
|---|---|---|---|
| 출력 토큰 | 33.9k | 7.9k | -77% |
| 입력 cache read | 1.89M | 0.79M | -58% |
| 걸린 시간 | 308초 | 88초 | -72% |
| 비용 | $1.43 | $0.67 | -54% |

한계: 팀장 모델이 실행마다 Opus/Sonnet 으로 달라 비용 편차가 크다(스킬의 `model:` 은 사용자가 `/이름` 으로 부를 때만 적용). 측정은 버전당 2회다.
