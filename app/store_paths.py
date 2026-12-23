"""Program files (not user data), both when run from source and as the installed app."""
import os, subprocess, sys

FROZEN = getattr(sys, "frozen", False)
APP = os.path.dirname(os.path.abspath(__file__))
REPO = APP if FROZEN else os.path.dirname(APP)
FIRMWARE = os.path.join(REPO, "firmware")
UI = os.path.join(APP, "ui", "index.html")
MACHOADI = (os.path.join(APP, "machoadi") if FROZEN else os.path.join(
    REPO, "macless-haystack", "endpoint", "external", "os-findmy-e", "tools", "machoadi"))
WORKER = ([os.path.join(os.path.dirname(sys.executable), "worker.exe")] if FROZEN
          else [sys.executable, os.path.join(APP, "worker.py")])


def start_worker(*args, env=None):
    """Start the helper process with its output (and errors) on a pipe and no console window."""
    return subprocess.Popen([*WORKER, *map(str, args)], env={**os.environ, **(env or {})},
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            creationflags=subprocess.CREATE_NO_WINDOW)
