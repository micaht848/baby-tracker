#!/usr/bin/env python3
"""Sets Dad Tracker up on a Mac, so it starts by itself and comes back if it stops. Safe to run again.

  python3 server/setup_mac.py            set up, or change the AI key
  python3 server/setup_mac.py --update   get the newest version and restart
  python3 server/setup_mac.py --status   is it running?
  python3 server/setup_mac.py --remove   stop it and don't start it again
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import plistlib
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = Path.home()
LABEL = "com.dadtracker.server"
SETTINGS = HOME / "Library/Application Support/Dad Tracker/settings.json"
PLIST = HOME / f"Library/LaunchAgents/{LABEL}.plist"
LOG = HOME / "Library/Logs/DadTracker.log"
DEFAULT_PORT = 8010
OUTSIDE_PORT = 8443


def read_settings() -> dict:
    try:
        return json.loads(SETTINGS.read_text())
    except (OSError, ValueError):
        return {}


def save_settings(data: dict) -> None:
    """Only this Mac user can read the file: it holds the AI key."""
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    new = SETTINGS.with_suffix(".new")
    new.unlink(missing_ok=True)
    with os.fdopen(os.open(new, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
        json.dump(data, f, indent=2)
    new.replace(SETTINGS)


def blocked_folder(root: Path, home: Path) -> str:
    """macOS keeps background programs out of these folders, so the app could not read its own files there."""
    for name in ("Desktop", "Documents", "Downloads", "Library/Mobile Documents"):
        if home / name in root.parents:
            return name.split("/")[-1].replace("Mobile Documents", "iCloud Drive")
    return ""


def plist(python: str) -> dict:
    return {
        "Label": LABEL, "ProgramArguments": [python, str(ROOT / "server/app_server.py")], "WorkingDirectory": str(ROOT),
        "RunAtLoad": True, "KeepAlive": True, "ThrottleInterval": 10, "StandardOutPath": str(LOG), "StandardErrorPath": str(LOG),
    }


def health(port: int, tries: int = 1) -> dict | None:
    for i in range(tries):
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{port}/api/health", timeout=3) as r:
                data = json.loads(r.read())
                return data if isinstance(data, dict) and data.get("app") == "dad-tracker" else None
        except (OSError, ValueError):
            if i + 1 < tries:
                time.sleep(1)
    return None


def taken(port: int) -> bool:
    import socket
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) == 0


def launchctl(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["launchctl", *args], capture_output=True, text=True)


def stop() -> None:
    launchctl("bootout", f"gui/{os.getuid()}/{LABEL}")
    for _ in range(20):  # it can take a moment to let go
        if launchctl("print", f"gui/{os.getuid()}/{LABEL}").returncode:
            return
        time.sleep(0.5)


def start(port: int) -> None:
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    stop()
    with PLIST.open("wb") as f:
        plistlib.dump(plist(sys.executable), f)
    r = launchctl("bootstrap", f"gui/{os.getuid()}", str(PLIST))
    if r.returncode:
        sys.exit(f"The Mac wouldn't start it: {r.stderr.strip()}")
    if not health(port, 15):
        sys.exit(f"It didn't start. The reason should be at the end of this file: {LOG}")


def report(port: int) -> None:
    h = health(port)
    if not h:
        print("Dad Tracker is not running on this Mac.")
        return
    print(f"Dad Tracker is running on this Mac. To see it here, open http://127.0.0.1:{port}")
    print("The AI key is saved." if h["ai"] else "There is no AI key yet, so the AI won't answer. Run this again to add one.")
    print("\nTo let your phones in, with Tailscale installed and signed in, run this once:")
    print(f"  tailscale serve --bg --https={OUTSIDE_PORT} {port}")


def set_up() -> None:
    where = blocked_folder(ROOT, HOME)
    if where:
        sys.exit(f"Move this folder out of {where} first, for example to {HOME / 'dad-tracker'}. macOS keeps background programs out of {where}.")
    data = read_settings()
    port = int(data.get("port") or DEFAULT_PORT)
    if not health(port):
        while taken(port):  # the other app may already be using it
            port += 1
    had = bool(data.get("anthropic_api_key"))
    print("Paste the AI key and press Return. It stays hidden as you paste.")
    key = getpass.getpass("Press Return to keep the one you have: " if had else "Press Return to skip for now: ").strip()
    if key and not key.startswith("sk-ant-"):
        sys.exit("That doesn't look like an AI key. It should start with sk-ant-. Nothing was changed.")
    data["port"] = port
    if key:
        data["anthropic_api_key"] = key
    save_settings(data)
    start(port)
    print()
    report(port)


def update(port: int) -> None:
    r = subprocess.run(["git", "-C", str(ROOT), "pull", "--ff-only"], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"Couldn't get the newest version. Nothing was changed.\n{r.stderr.strip()}")
    print(r.stdout.strip())
    start(port)
    print("Up to date and running. Phones get it the next time they open the app.")


def main() -> None:
    p = argparse.ArgumentParser(description="Set Dad Tracker up on this Mac.")
    for name, text in (("update", "get the newest version"), ("status", "is it running?"), ("remove", "stop it for good")):
        p.add_argument(f"--{name}", action="store_true", help=text)
    a = p.parse_args()
    if sys.platform != "darwin":
        sys.exit("This is for a Mac. On another computer, run server/app_server.py yourself.")
    if sys.version_info < (3, 9):
        sys.exit("This needs Python 3.9 or newer.")
    port = int(read_settings().get("port") or DEFAULT_PORT)
    if a.update:
        update(port)
    elif a.status:
        report(port)
    elif a.remove:
        stop()
        PLIST.unlink(missing_ok=True)
        print(f"Stopped. The AI key is still saved in {SETTINGS}. Delete that file to remove it.")
    else:
        set_up()


if __name__ == "__main__":
    main()
