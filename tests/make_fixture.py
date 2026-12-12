"""재현성 검사용 합성 인사데이터를 만든다. 실제 인물·사번이 아니다.

일부 직원은 일부러 같은 지표 값을 갖게 해서 동점자(가명키 순번 결정)를 만든다.
사용법: python make_fixture.py <출력.xlsx>
"""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hr-risk", "scripts"))
from xlsx_io import write_workbook  # noqa: E402

AS_OF = "2026-11-30"
MONTHS = [f"{y}-{m:02d}" for y in (2025, 2026) for m in range(1, 13)][:23]  # 2025-01 ~ 2026-11
SUR = "김이박최정강조윤장임"
GIV = ["민준", "서연", "도윤", "하은", "지호", "수아", "예준", "지유", "시우", "채원"]


def build(path):
    emps, att, rev, comp = [], [], [], []
    for i in range(80):
        eid = f"E{10001 + i}"
        # 0~19번은 4명씩 같은 값(동점자 묶음), 나머지는 무작위
        seed = i // 4 if i < 20 else 100 + i
        r = random.Random(seed)
        div = ["개발본부", "영업본부"][i % 2]
        team = f"{div[:2]}{(i // 2) % 4 + 1}팀"
        hire = f"{r.randint(2015, 2025)}-{r.randint(1, 12):02d}-01"
        emps.append({
            "employee_id": eid, "as_of": AS_OF, "division_name": div, "org_unit_name": team,
            "employment_status": "휴직" if i == 79 else "재직", "employment_type": "정규직",
            "hire_date": hire, "base_annual_krw10k": r.randint(4000, 9000),
            "annual_leave_granted": 15, "annual_leave_used": r.randint(0, 15),
            "last_rating": "B", "name": SUR[i % 10] + GIV[(i // 10) % 10],
            "sex": "M" if i % 2 else "F", "age": 25 + i % 30,
        })
        base_ot = r.uniform(0, 30)
        for k, m in enumerate(MONTHS):
            if m < hire[:7]:
                continue
            att.append({"employee_id": eid, "pay_month": m,
                        "overtime_hours": round(base_ot + (k > 17) * r.uniform(0, 20), 1),
                        "late_count": r.randint(0, 2), "absent_days": 0})
        for cyc, fin in (("2024H2", "2025-01-20"), ("2025H1", "2025-07-20"), ("2025H2", "2026-01-20")):
            rev.append({"employee_id": eid, "cycle_id": cyc, "final_rating": r.choice("SABBCD"),
                        "self_score": r.randint(2, 5), "status": "확정", "finalized_at": fin})
        comp.append({"employee_id": eid, "effective_from": "2026-03-01", "change_reason": "정기인상",
                     "change_pct": r.choice([0, 1.5, 3, 5]), "band_min_krw10k": 4500, "band_max_krw10k": 8500})
    sheets = []
    for name, rows in (("v_employees_current", emps), ("v_attendance_monthly", att),
                       ("hr_performance_reviews", rev), ("hr_compensation_history", comp)):
        hdr = list(rows[0].keys())
        sheets.append((name, hdr, [[row.get(h) for h in hdr] for row in rows]))
    sheets.insert(0, ("개요", ["항목", "내용"], [["기준일", AS_OF]]))
    write_workbook(path, sheets)


if __name__ == "__main__":
    build(sys.argv[1])
