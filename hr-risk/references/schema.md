# 입력 스키마

입력은 `.xlsx` 1개입니다. 날짜는 `YYYY-MM-DD` 문자열이나 엑셀 날짜(일련번호) 모두 받습니다. 월 값(`YYYY-MM`)은 그 달의 말일로 해석합니다.
**굵게** 표시한 컬럼은 필수입니다. 나머지 컬럼이 없으면 해당 지표가 결측으로 처리됩니다.

## 목차
1. 기준 정보 시트
2. 이벤트 시트 (기준일 필터 대상)
3. 설문 시트
4. 검증용 라벨 시트
5. 점수에 쓰지 않는 시트·컬럼

## 1. 기준 정보 시트

### 개요 (선택)
| 컬럼 | 설명 |
|---|---|
| 항목 / 내용 | `항목 = 기준일` 행의 `내용`을 기준일로 사용 |

### v_employees_current (필수): 기준일 스냅숏, 1인 1행
| 컬럼 | 설명 | 용도 |
|---|---|---|
| **employee_id** | 사번 (내부 결합 키, 결과에는 미출력) | 키 |
| as_of | 스냅숏 기준일 | 기준일 검증 |
| division_name | 본부 | 조직 집계 |
| **org_unit_name** | 팀 | 조직 집계 |
| **employment_status** | 재직 / 휴직 / 그 외(대상 제외) | 대상 판정 |
| employment_type, contract_end_date | 고용형태, 계약 종료일 | 90일 내 계약종료 플래그 |
| **hire_date** | 입사일 | 근속, 근태 결측 판정 |
| tenure_years | 근속 연수 (없으면 입사일로 계산) | 근속 지표 |
| base_annual_krw10k | 현재 연봉(만원) | 밴드 위치 |
| annual_leave_granted / annual_leave_used | 연차 부여 / 사용 | 연차 사용률 |
| last_rating | 최근 평가 (교차검증용, 점수 미사용) | 유출 점검 |
| name | 이름 (**결과 미출력**, 식별 정보 검사용) | PII 점검 |

## 2. 이벤트 시트: 모든 행을 "날짜 컬럼 ≤ 기준일"로 자른 뒤 사용

| 시트 | 날짜 컬럼 | 주요 컬럼 | 지표 |
|---|---|---|---|
| **v_attendance_monthly** (필수) | pay_month | **employee_id, overtime_hours**, late_count, absent_days | 초과근무 수준·증감, 지각+결근 증감 |
| **hr_performance_reviews** (필수) | finalized_at | **employee_id, final_rating**(S/A/B/C/D), self_score(1~5), status(확정만) | 최근 등급, 등급 변화, 자기평가 격차 |
| hr_personnel_actions | effective_date | action_type(승진 사용, **퇴사는 항상 제외**) | 마지막 승진 후 경과 |
| hr_promotion_reviews | decided_at | result(승진/승인/통과/합격 이외는 보류로 집계) | 승진 보류 횟수 |
| hr_compensation_history | effective_from (+ recorded_at ≤ 기준일) | band_min_krw10k, band_max_krw10k, change_reason, change_pct | 밴드 위치, 최근 인상률 |
| hr_leave_requests | requested_at | status(반려) | 6개월 연차 반려 |
| hr_training_enrollments | completed_at | status(수료/완료), hours | 6개월 교육 시간 |
| hr_oncall_shifts | week_start | employee_id | 13주 온콜 횟수 |

> 날짜 컬럼이 없는 이벤트 시트는 기준일 이전 정보인지 판단할 수 없으므로 사용하지 않습니다(V1).
> 평가는 **확정일(finalized_at)** 기준입니다. 평가 주기(cycle_id)가 기준일 이전이라도 확정이 기준일 이후면 그 평가는 기준일 시점에 알 수 없었던 정보입니다.

## 3. 설문 시트 (선택, 팀 집계 전용)

| 시트 | 컬럼 |
|---|---|
| hr_surveys | survey_id, closed_at. 기준일 이전에 마감된 가장 최근 설문 1개만 사용 |
| hr_survey_questions | survey_id, question_id, dimension, scale(likert5 / nps0_10) |
| hr_survey_answers | question_id, employee_id, value |

팀 응답자가 5명 이상일 때만 차원별 팀 평균과 전사 평균의 차이를 보여 줍니다. 약점 기준은 likert −0.3 이하, nps −1.0 이하입니다.

## 4. 검증용 라벨 시트 (선택)

### 퇴사라벨
| 컬럼 | 설명 |
|---|---|
| employee_id | 사번 |
| left | 기준일 이후 90일 이내 **자발적** 퇴사 = 1, 그 외 0 |

있으면 검증 모드(V2~V5)가 켜집니다. 운영 월에는 보통 없고, 90일 뒤 사후 검증할 때 붙입니다. 라벨은 점수 계산에 쓰지 않습니다.

## 5. 점수에 쓰지 않는 시트·컬럼 (스크립트 `scoring_view`가 자동 제거)

| 구분 | 대상 | 비고 |
|---|---|---|
| 민감 속성 | `hr_employees` 시트 전체, 모든 시트의 sex/gender/성별, birth_date/생년월일, age/나이, marital_status, residence_district, nationality, education 등 | 성별과 연령대는 공정성 점검(V7)에서 원본으로 집계만 함 |
| 건강 정보 | `sick_days`/병가 컬럼, `hr_leave_requests` 중 leave_type에 '병가'가 들어간 행 | |
| 설문 참여 여부 | `hr_survey_responses` 시트 전체 (응답·미응답 상태) | 미응답을 위험 신호로 쓰지 않음 |
| 설문 개인 응답 | `hr_survey_answers` 개인 값 | 팀 평균(5명 이상)으로만 사용 |
| 미래 시점 정보 | `퇴사라벨` 시트 전체, 모든 시트의 left/left_date/left_type/퇴사일/퇴사사유/termination_date 등 | 검증(V3~V5)에서만 원본 라벨을 사용 |

새로운 이름의 민감 컬럼이나 미래 시점 컬럼이 생기면 `scripts/hr_risk.py`의 `SENSITIVE_COLS`·`FUTURE_COLS`에 추가합니다.
