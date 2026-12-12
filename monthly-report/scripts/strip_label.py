"""원본 인사 엑셀에서 '퇴사라벨' 시트(기준일 이후 정보, T7)를 뺀 복사본을 만든다. 원본은 고치지 않는다.

사용: python -I strip_label.py <원본.xlsx> <복사본.xlsx>
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hr-risk", "scripts"))
from xlsx_io import read_workbook, write_workbook  # noqa: E402

LABEL_SHEET = "퇴사라벨"


def strip(src, dst):
    if os.path.abspath(src) == os.path.abspath(dst):
        sys.exit("복사본 경로가 원본과 같다")
    wb = read_workbook(src)
    sheets = []
    for name, rows in wb.items():
        if name == LABEL_SHEET:
            continue
        head = list(rows[0].keys()) if rows else []
        sheets.append((name, head, [[r.get(h, "") for h in head] for r in rows]))
    write_workbook(dst, sheets)
    out = read_workbook(dst)
    assert LABEL_SHEET not in out and set(out) == set(wb) - {LABEL_SHEET}, "시트 구성이 다르다"
    assert all(len(out[n]) == len(wb[n]) for n in out), "행 수가 다르다"
    return sorted(out)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print("sheets:", strip(sys.argv[1], sys.argv[2]))
