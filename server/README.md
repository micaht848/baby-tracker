# Running Dad Tracker on a Mac

`app_server.py` serves the app's files, `/api/ai` and `/api/recalls`. It needs Python 3.9 or newer and nothing else. It listens only to the Mac itself. Phones reach it through [Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve), which gives it an https address that only the family's own devices can open.

The same `index.html`, `sw.js` and scripts run on Netlify and here. Only the two functions exist twice: `netlify/functions/*.mjs` and `server/*.py`. `tests/test_server.py` checks that both recall checks give the same answers.

## Set up

1. `git clone https://github.com/micaht848/baby-tracker.git ~/dad-tracker` (not in Desktop, Documents, Downloads or iCloud: macOS keeps background programs out of those)
2. `python3 ~/dad-tracker/server/setup_mac.py`, which asks for the AI key and keeps it in `~/Library/Application Support/Dad Tracker/settings.json`, readable only by that Mac user. Never put the key in this repository: it is public.
3. `tailscale serve --bg --https=8443 8010` (setup prints the exact line)

Use a port for each app on the Mac, not a folder such as `/dad`. Apps that share an address also share what the browser saves, and "Delete everything" in one would erase the other.

Tailscale for Mac runs only while a user is signed in, so after a restart someone has to sign in to the Mac before phones can connect.

Other commands: `setup_mac.py --update`, `--status`, `--remove`.

## Opening without internet

`sw.js` keeps a copy of the app on each phone. Opening the app asks the server first, so an update shows up the next time it opens. The saved copy is used only when the server doesn't answer within 2.5 seconds. Fonts, icons and the label reader under `assets/` are saved once: to change one, give it a new name. To test: `node tests/offline.js`.
