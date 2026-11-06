"""Print a SHA-256 fingerprint of everything inside a workbook (sheet names and
every cell value, in order). Two workbooks with the same fingerprint hold
exactly the same data, even if the .xlsx files differ in zip timestamps.

    python validator/fingerprint.py cases.xlsx
"""
import hashlib
import sys

from openpyxl import load_workbook


def fingerprint(path):
    h = hashlib.sha256()
    wb = load_workbook(path, read_only=True)
    for ws in wb.worksheets:
        h.update(("#" + ws.title + "\n").encode())
        for row in ws.iter_rows(values_only=True):
            h.update((repr(row) + "\n").encode())
    wb.close()
    return h.hexdigest()


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(fingerprint(p), p)
