# Tests

`bash run_tests.sh` builds small fake packages (good and broken) in `tests/work/` and runs the three validators on them. Each line shows the expected and actual result, and should end in `OK`.

- Needs Python 3, Pillow and openpyxl. psd-tools is optional: some cases run as if it were missing (`nopt.py`), the same as inside ChatGPT.
- It takes about 12 minutes. `run_v22.sh` (called at the end) covers the six helper scripts.
- Last run: `test-results.txt` (109/109 OK, 8 Dec 2026).
- `real_retest.py` runs the helper scripts on the real PSD and PSB from the ChatGPT retest (not in the repo, too large). Last run: `real-retest-results.txt` (9/9 OK).
