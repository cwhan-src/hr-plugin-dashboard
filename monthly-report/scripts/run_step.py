"""월간 보고 단계 실행기. 계약 파일과 요약을 스크립트가 정해진 값으로 쓴다(모델이 해석해 쓰지 않음 → 토큰·재작업 절감).

  python -I run_step.py analyst <원본.xlsx> <RUN> <기준일>   → RUN/01_analyst.json, RUN/summary.md
  python -I run_step.py dashboard <RUN>                      → RUN/02_dashboard.json (+ dashboard.html, dashboard_share.html)

표준 출력 마지막 줄: 한 줄 JSON. 종료 코드 0 정상, 2 기준값 불일치, 3 금지 표현 검출, 그 밖은 하위 스크립트 실패.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "hr-risk", "scripts"))
sys.path.insert(0, HERE)
from xlsx_io import read_workbook  # noqa: E402
from strip_label import strip  # noqa: E402

HR_RISK = os.path.join(ROOT, "hr-risk", "scripts", "hr_risk.py")
DASH = os.path.join(ROOT, "make_dashboard", "scripts", "make_dashboard.py")
PROB = re.compile(r"(퇴사|이직|퇴직)\s*(확률|가능성)\s*(은|는|이|가|:)?\s*\d+(\.\d+)?\s*%|\d+(\.\d+)?\s*%\s*(의\s*)?(퇴사|이직|퇴직)?\s*(확률|가능성)")


def run(script, *args):
    # -I 는 PYTHONIOENCODING 을 무시하므로 -X utf8 로 출력 인코딩을 고정한다
    p = subprocess.run([sys.executable, "-I", "-X", "utf8", script, *args], capture_output=True, text=True, encoding="utf-8")
    if p.returncode != 0:
        sys.stderr.write(p.stdout[-2000:] + p.stderr[-2000:])
        sys.exit(p.returncode)
    return json.loads(p.stdout.strip().splitlines()[-1])


def fail(code, msg):
    # 오류는 무엇을 어떻게 고칠지까지 한 줄로 알린다(팀장이 사용자에게 그대로 전한다)
    sys.stderr.write(msg + "\n")
    sys.exit(code)


def dump(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def counts(r):
    g = r["grades"]
    high, mid, low = g.get("상", 0), g.get("중", 0), g.get("하", 0)
    total = r["eligible"] + r["contract_end"] + r["on_leave"] + r["hold"]
    return {"total": total, "high": high, "mid": mid, "low": low, "unclassified": total - high - mid - low}


def analyst(src, run_dir, as_of):
    os.makedirs(run_dir, exist_ok=True)
    wb = read_workbook(src)
    staff = len(wb.get("v_employees_current", []))
    copy = os.path.join(run_dir, "_src_nolabel.xlsx")
    strip(src, copy)  # T7: 퇴사라벨 시트를 뺀 복사본만 분석에 넣는다
    r = run(HR_RISK, "--input", copy, "--out", run_dir, "--as-of", as_of)
    c = counts(r)
    if r["as_of"] != as_of or c["total"] != staff:  # T3, T1
        fail(2, f"T1/T3: 결과 기준일 {r['as_of']}·인원 {c['total']} ≠ 원본 {as_of}·{staff}명. 원본 파일과 기준일 인자를 확인한 뒤 다시 실행")
    result = next(o for o in r["outputs"] if o.endswith(".xlsx"))
    summary = os.path.join(run_dir, "summary.md")
    lines = [f"- 기준일 {as_of} 현재 직원 {c['total']}명: 상 {c['high']}명, 중 {c['mid']}명, 하 {c['low']}명, 미분류 {c['unclassified']}명"
             f"(휴직 {r['on_leave']}, 90일 내 계약종료 {r['contract_end']}, 판단 보류 {r['hold']})."]
    lines += [f"- {t}" for t in r["three_lines"][1:3]]
    lines.append("- 점수는 먼저 확인할 순서이며 확률이 아닙니다.")
    text = "\n".join(lines) + "\n"
    if PROB.search(text):  # T6
        fail(3, f"T6: 요약에 확률 표현 '{PROB.search(text).group(0)}'. hr-risk 3줄 요약 문구를 확인")
    with open(summary, "w", encoding="utf-8") as f:
        f.write(text)
    out = {"as_of": as_of, **c, "result_file": os.path.abspath(result), "summary_file": os.path.abspath(summary), "label_sheet_used": False}
    dump(os.path.join(run_dir, "01_analyst.json"), out)
    # checks 는 서브에이전트가 특이사항을 판단할 재료다. 계약 파일에는 넣지 않는다
    return {**out, "checks": {"unclassified_pct": round(100 * c["unclassified"] / c["total"], 1), "rows": {k: len(v) for k, v in wb.items()}, **{k: r[k] for k in ("on_leave", "contract_end", "hold", "excluded_after_asof_rows")}}}


def dashboard(run_dir):
    a = json.load(open(os.path.join(run_dir, "01_analyst.json"), encoding="utf-8"))
    r = run(DASH, "--result", a["result_file"], "--source", os.path.join(run_dir, "_src_nolabel.xlsx"), "--out", run_dir)
    files = {("share" if o.endswith("_share.html") else "internal"): os.path.abspath(o) for o in r["outputs"]}
    for p in files.values():
        html = open(p, encoding="utf-8").read()
        # 2주차 템플릿의 예시 구절("40점은 '퇴사 확률 40%'가 아니라 ...")도 T6 에 걸리므로 이번 출력에서만 뺀다
        html = re.sub(r"예: \d+점은 '[^']*'가 아니라 '[^']*'이라는 뜻이며, ", "", html)
        # 화면 요약 첫 줄이 평가 대상(등급 산정)만 말하므로 전체 직원 수(T1)를 함께 적는다
        html = re.sub(r"평가 대상 (\d+)명 중", lambda m: f"현재 직원 {a['total']}명(평가 대상 {m.group(1)}명, 미분류 {a['unclassified']}명) 중", html, count=2)
        if PROB.search(html):  # T6
            fail(3, f"T6: {os.path.basename(p)}에 확률 표현 '{PROB.search(html).group(0)}'. make_dashboard 템플릿 문구를 확인")
        if f"현재 직원 {a['total']}명" not in html:  # T1
            fail(2, f"T1: {os.path.basename(p)}에 전체 인원 {a['total']}명이 없음. make_dashboard 3줄 요약 첫 문장('평가 대상 N명 중')이 바뀌었는지 확인")
        with open(p, "w", encoding="utf-8") as f:
            f.write(html)
    out = {"as_of": a["as_of"], **{k: a[k] for k in ("total", "high", "mid", "low", "unclassified")}, "files": files}  # T4: 숫자는 01 그대로
    dump(os.path.join(run_dir, "02_dashboard.json"), out)
    return out


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "analyst" and len(sys.argv) == 5:
        res = analyst(*sys.argv[2:])
    elif len(sys.argv) == 3 and sys.argv[1] == "dashboard":
        res = dashboard(sys.argv[2])
    else:
        sys.exit(__doc__)
    assert res["high"] + res["mid"] + res["low"] + res["unclassified"] == res["total"]  # T2
    print(json.dumps(res, ensure_ascii=False))
