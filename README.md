# LIFELINE - Iteration 1 - Group 65

Adina Ahmad (24I-2594), Hifsa Khattak (24I-2511), Khadija Bhatti (24I-2606), section DS-A.

## Install (Windows 11, once)

```
py -m pip install openpyxl reportlab
```

## Rebuild everything (run inside this folder)

```
py generator\generate.py --seed 65 --out cases.xlsx
py validator\make_tests.py cases.xlsx
py validator\report.py cases.xlsx validation_report.txt
py docs\md_to_pdf.py approach.md approach_note.pdf
py docs\build_proposal.py
```

## What is in this folder

| Item | Content |
|---|---|
| `cases.xlsx` | the 50 cases, 20 sheets, written by the generator |
| `generator/` | the generator and its README |
| `validator/` | the validator, its README and `tests/` with the valid and broken copies |
| `validation_report.txt` | output of the validator on `cases.xlsx` and on every test copy, plus the reproducibility check |
| `approach.md`, `approach_note.pdf` | the two-page approach note (same text) |
| `proposal.pdf` | algorithm-selection report (page 1) and work division (page 2) |
| `docs/` | scripts that build the two PDFs |
| `members.txt`, `repository.txt` | group details and the GitHub link |
