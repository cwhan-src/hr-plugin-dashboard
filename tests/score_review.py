"""검토자 답을 정답과 맞춰 본다.  python -X utf8 tests/score_review.py <답 폴더> <정답.json>

답 폴더: <사례>_<회차>.txt (검토자 답 원문). 정답: {"b01": "PASS", "b02": "FAIL T6", ...}
틀린 사례를 보고 프롬프트를 고치면 그 사례는 더 이상 처음 보는 사례가 아니다. 새 사례로 다시 잰다.
"""
import glob
import json
import os
import re
import sys


def parse(text):
    v = re.search(r"verdict\W*(PASS|FAIL)", text)
    failed = re.search(r"failed\W*?:(.*)", text)
    return " ".join([v.group(1) if v else "?"] + sorted(set(re.findall(r"T[1-7]", failed.group(1) if failed else ""))))


def score(folder, key_path):
    ok = n = 0
    for name, want in json.load(open(key_path, encoding="utf-8")).items():
        got = [parse(open(p, encoding="utf-8").read()) for p in sorted(glob.glob(os.path.join(folder, name + "_*.txt")))]
        hit = sum(g == want for g in got)
        ok, n = ok + hit, n + len(got)
        print(f"{name} 정답 {want:10} {hit}/{len(got)}" + ("" if hit == len(got) else "  답: " + " | ".join(got)))
    print(f"합계 {ok}/{n}")


if __name__ == "__main__":
    assert parse("**verdict:** FAIL\nfailed: T5 T1\nevidence: T5=x") == "FAIL T1 T5" and parse("verdict: PASS\nfailed:\nevidence: T6") == "PASS"
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    score(*sys.argv[1:])
