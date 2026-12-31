# Saved Records Tests (Job 1)

Automated Playwright + Python `unittest` suite proving that saved family records survive every page load, app upgrades from `previous-version/`, older record shapes, backup/restore, a full phone, and delete/undo.

## Run

From the `app/` folder:

```bash
python3 -m unittest discover -s tests/records -v
```

Requires Python 3 and Playwright with Chromium (`pip install playwright && python3 -m playwright install chromium`). All external network calls and `/api/ai` are blocked or mocked; tests use only synthetic data for an invented child ("Sam").

## Keys updated on purpose when opening all pages

- `ai-used`: updated to today's date and incremented when `research`, `toys`, `tips`, and `home` load AI content while `ai-share` is `"yes"`.
- `sleep-log`: opening Bedtime appends a blank entry for tonight (`{night, steps: {}, bedtime: null, wake: null}`) while keeping all previously saved nights untouched.
- `ms-version`, `ms-data-all`, `ms-data-before-cdc`: on upgrade from pre-CDC records, `loadMsData()` saves a backup in `ms-data-before-cdc`, migrates ticks to `ms-data-all`, and records `ms-version = "cdc-2022"`.
- `pack-lists`: if absent, `getPackLists()` creates default lists and migrates ticks from legacy `packing-<band>`.
- `bed-lamp-added`, `weekly-start`: set once if absent when Bedtime or This week opens.

## Before you run these

- Set `DAD_PREV_DIR` to a folder holding the older `index.html` to test upgrades from.
- `test_item9_records`, `test_item10_remove_ai_pages` and `test_item11_emergency_phrases` compare with `../results/before-pocket-deck/index.html`, which is in Devin's results zip and not in this repository.
- Run them with a daytime clock (for example `TZ=America/Chicago` in the afternoon). From 6 PM to 10 PM Home shows the bedtime card, which has no "10-min play" button, so the play tests fail.
