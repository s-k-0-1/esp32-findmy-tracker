"""Helper process for the app: runs esptool or one of the CoreADI emulator scripts.

    worker esptool --port COM5 flash-id
    worker auth_probe.py --macadi ...
"""
import os, runpy, sys

import store_paths

sys.stdout.reconfigure(encoding="utf-8", errors="replace", write_through=True)
sys.stderr.reconfigure(encoding="utf-8", errors="replace", write_through=True)
sys.stdin.reconfigure(encoding="utf-8")

name, sys.argv = sys.argv[1], sys.argv[1:]
if name == "esptool":
    import esptool
    esptool._main()
else:
    script = os.path.join(store_paths.MACHOADI, os.path.basename(name))
    sys.path.insert(0, store_paths.MACHOADI)
    runpy.run_path(script, run_name="__main__")
