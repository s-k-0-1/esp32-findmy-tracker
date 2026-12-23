"""Where the app keeps its data. Everything is in one folder, outside the program itself, so
updating, uninstalling or logging out never deletes tags, keys or history.

    <user folder>\\FindMyTracker\\
        keys\\         private key of each tag (back this up!)
        history.db    every location ever fetched
        apple\\        Apple login + emulated Mac identity
        settings.json
"""
import json, os, shutil, sys

from store_paths import FROZEN, REPO

DATA = os.environ.get("FINDMY_DATA") or os.path.join(os.path.expanduser("~"), "FindMyTracker")
KEYS = os.path.join(DATA, "keys")
APPLE = os.path.join(DATA, "apple")
SETTINGS = os.path.join(DATA, "settings.json")
OLD_APPLE = os.environ.get("FINDMY_OLD_DATA", r"C:\mh_data")   # used by the script version

if not FROZEN:
    sys.path.insert(1, REPO)
import findmy_client, history  # noqa: E402  (shared with the script version)

findmy_client.KEYS_DIR = KEYS
history.DB_PATH = os.path.join(DATA, "history.db")


def write_json(path, value):
    with open(path + ".part", "w", encoding="utf-8") as f:
        json.dump(value, f)
    os.replace(path + ".part", path)


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, ValueError):
        return {}


def prepare():
    """Create the data folder; on the very first run take over the script version's Apple login."""
    first_run = not os.path.isdir(APPLE)
    os.makedirs(KEYS, exist_ok=True)
    if first_run:
        temp = APPLE + ".new"
        shutil.rmtree(temp, ignore_errors=True)
        os.makedirs(temp)
        for name in ("CoreADI.x86_64", "auth_adi.json", "macos-adi"):
            old = os.path.join(OLD_APPLE, name)
            if os.path.isdir(old):
                shutil.copytree(old, os.path.join(temp, name))
            elif os.path.isfile(old):
                shutil.copy2(old, temp)
        os.replace(temp, APPLE)


def import_folder(folder):
    """Copy tags (keys) and history from the script version's folder. Never overwrites a tag."""
    source = os.path.join(folder, "keys") if os.path.isdir(os.path.join(folder, "keys")) else folder
    names = [n[:-5] for n in os.listdir(source) if n.endswith(".keys")]
    added, skipped = [], []
    for name in names:
        if os.path.exists(os.path.join(KEYS, name + ".keys")):
            skipped.append(name)
            continue
        for suffix in ("_keyfile", ".keys"):
            if os.path.isfile(os.path.join(source, name + suffix)):
                shutil.copy2(os.path.join(source, name + suffix), KEYS)
        added.append(name)
    old_db, points = os.path.join(folder, "history.db"), 0
    if os.path.isfile(old_db):
        with history._conn() as c:
            c.commit()
            c.execute("ATTACH ? AS old", (old_db,))
            before = c.total_changes
            c.execute("INSERT OR IGNORE INTO reports SELECT * FROM old.reports")
            points = c.total_changes - before
    return {"added": added, "skipped": skipped, "points": points}
