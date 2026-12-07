# Tests

`bash run_tests.sh` builds small fake packages (good and broken) in `tests/work/` and runs the three validators on them. Each line shows the expected and actual result, and should end in `OK`.

- Needs Python 3, Pillow and openpyxl. psd-tools is optional: some cases run as if it were missing (`nopt.py`), the same as inside ChatGPT.
- It takes about 8 minutes.
- Last run: `test-results.txt` (62/62 OK, 7 Dec 2026).
