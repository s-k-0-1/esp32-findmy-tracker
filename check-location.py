"""List a tag's recent locations in the terminal.
Usage: .venv\\Scripts\\python check-location.py [tag] [days]
       e.g.  .venv\\Scripts\\python check-location.py bag 7
       (no tag given -> the first tag in keys\\)
"""
import sys
from datetime import datetime
from findmy_client import get_locations, list_tags

if len(sys.argv) > 1:
    tag = sys.argv[1]
else:
    tags = list_tags()
    if not tags:
        sys.exit("No tags yet - create one with 'Add New Tag.bat'.")
    tag = tags[0]
days = int(sys.argv[2]) if len(sys.argv) > 2 else 7
points = get_locations(tag, days)
print(f"{len(points)} report(s) in the last {days} day(s) for '{tag}'")
for p in points:
    when = datetime.fromtimestamp(p["time"]).strftime("%Y-%m-%d %H:%M")
    print(f"{when}  {p['lat']:.6f}, {p['lon']:.6f}  (±{p['accuracy']} m)  "
          f"https://maps.google.com/?q={p['lat']},{p['lon']}")
