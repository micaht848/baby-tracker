# Medicine & Emergency Safety Tests (Job 2)

Automated Playwright + Python `unittest` suite verifying medicine timing rules, safe dosing wording, Ask emergency detection, and Emergency button reachability across day and night looks.

## Run

From the `app/` folder:

```bash
python3 -m unittest discover -s tests/safety -v
```

These tests watch protected code without modifying it. External network calls and `/api/ai` are blocked/mocked; tests use only synthetic data for an invented child ("Sam").

All 7 safety tests pass, including `test_1b_both_pages_show_same_not_before_time` (resolved in Job 3 when Medicine exposed the shared `doseTiming()` notice) and `test_6_emergency_button_uncovered_when_ai_ask_open` (added in Job 4).
