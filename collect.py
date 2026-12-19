"""Fetch the last 7 days of reports for every tag and save new ones to history.db.
Run by the "AirTag history" scheduled task every 30 minutes (and safe to run by hand):
    .venv\\Scripts\\python collect.py
Appends one line per run to collect.log.
"""
import os, sys, time
from datetime import datetime
import history
from findmy_client import get_locations, list_tags

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "collect.log")


def log(msg):
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S}  {msg}"
    print(line)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def main():
    parts, failed = [], False
    for tag in list_tags():
        try:
            new = history.save(tag, get_locations(tag, 7))
            parts.append(f"{tag} +{new}")
        except Exception as e:
            failed = True
            parts.append(f"{tag} FAILED ({type(e).__name__}: {e})")
    log(", ".join(parts) if parts else "no tags in keys\\")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
