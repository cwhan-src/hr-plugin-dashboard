"""품질 보증: 같은 인사데이터로 hr-risk → make_dashboard 전체를 3번 처음부터 돌려
모든 산출물(결과 엑셀, 요약 md, 매핑, 대시보드 2개)이 바이트 단위로 같은지 검사한다.

사용법: python check_repro.py [--gap 초]   (종료 코드 0 = 3회 모두 동일)
--gap 61을 주면 실행 사이에 분이 바뀌어, 실행 시각이 결과에 박히는 문제도 잡힌다.
"""
import argparse
import hashlib
import os
import subprocess
import sys
import tempfile
import time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RUNS = 3


def run(args):
    p = subprocess.run([sys.executable, "-I", *args], capture_output=True)
    assert p.returncode == 0, (p.stdout + p.stderr).decode("utf-8", "replace")


def digests(folder):
    out = {}
    for base, _, files in os.walk(folder):
        for f in files:
            path = os.path.join(base, f)
            out[os.path.relpath(path, folder)] = hashlib.sha256(open(path, "rb").read()).hexdigest()
    return dict(sorted(out.items()))


def pipeline(src, out):
    res_dir = os.path.join(out, "result")
    keymap = os.path.join(out, "private", "keymap.csv")
    os.makedirs(os.path.dirname(keymap))
    run([os.path.join(ROOT, "hr-risk", "scripts", "hr_risk.py"), "--input", src, "--out", res_dir, "--keymap", keymap])
    res = os.path.join(res_dir, "HR리스크_2026-11-30기준.xlsx")
    run([os.path.join(ROOT, "make_dashboard", "scripts", "make_dashboard.py"),
         "--result", res, "--source", src, "--keymap", keymap, "--out", os.path.join(out, "dashboard")])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gap", type=float, default=0)
    gap = ap.parse_args().gap
    tmp = tempfile.mkdtemp(prefix="hr_repro_")
    src = os.path.join(tmp, "fixture.xlsx")
    run([os.path.join(ROOT, "tests", "make_fixture.py"), src])
    seen = []
    for i in range(RUNS):
        if i and gap:
            time.sleep(gap)
        out = os.path.join(tmp, f"run_{i}")
        pipeline(src, out)
        seen.append(digests(out))
    same = all(d == seen[0] for d in seen)
    print(f"전체 파이프라인 {RUNS}회: {'동일' if same else '다름'}")
    for f in seen[0]:
        hs = [d.get(f, "-")[:8] for d in seen]
        print(f"  {'OK ' if len(set(hs)) == 1 else 'NG '} {f}: {hs}")
    sys.exit(0 if same else 1)


if __name__ == "__main__":
    main()
