# PyInstaller recipe (run through build.ps1). Makes one folder with two programs that share
# their libraries: FindMyTracker.exe (the window) and worker.exe (hidden helper).
import os
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules, copy_metadata

REPO = os.path.dirname(SPECPATH)
MACHOADI = os.path.join(REPO, "macless-haystack", "endpoint", "external", "os-findmy-e")

window = Analysis(["main.py"], pathex=[SPECPATH, REPO],
                  datas=[("ui", "ui"), (os.path.join(REPO, "firmware"), "firmware"),
                         (os.path.join(REPO, "LICENSE"), "licenses"),
                         (os.path.join(MACHOADI, "LICENSE"), "licenses/os-findmy-e")])
# The emulator scripts are plain files run by the helper, so list what they import.
worker = Analysis(["worker.py"], pathex=[SPECPATH],
                  binaries=collect_dynamic_libs("unicorn"),
                  datas=[(os.path.join(MACHOADI, "tools", "machoadi", "*.py"), "machoadi"),
                         *collect_data_files("esptool"), *collect_data_files("findmy"),
                         *collect_data_files("anisette"),
                         *(m for name in ("FindMy", "Anisette", "aiohttp", "unicorn") for m in copy_metadata(name))],
                  hiddenimports=[*collect_submodules("esptool"), *collect_submodules("findmy"),
                                 *collect_submodules("unicorn"), "argparse", "asyncio", "getpass", "hmac", "locale",
                                 "logging", "platform", "plistlib", "secrets", "shutil", "ssl", "struct",
                                 "urllib.error", "urllib.request", "uuid", "zlib"])

window_exe = EXE(PYZ(window.pure), window.scripts, exclude_binaries=True, name="FindMyTracker",
                 console=False, icon="build/icon.ico")
worker_exe = EXE(PYZ(worker.pure), worker.scripts, exclude_binaries=True, name="worker", console=True)
COLLECT(window_exe, window.binaries, window.datas, worker_exe, worker.binaries, worker.datas,
        name="FindMyTracker")

# The CoreADI emulator runs code it generates, which Control Flow Guard kills. PyInstaller's stub
# has that flag on and python.exe does not, so clear it on the helper only.
import struct
with open(os.path.join(DISTPATH, "FindMyTracker", "worker.exe"), "r+b") as f:
    f.seek(0x3C)
    flags_at = struct.unpack("<I", f.read(4))[0] + 24 + 70  # PE header + optional header offset
    f.seek(flags_at)
    flags = struct.unpack("<H", f.read(2))[0]
    f.seek(flags_at)
    f.write(struct.pack("<H", flags & ~0x4000))

# pip records the folder FindMy was installed from, which includes the builder's user name.
import glob
for path in glob.glob(os.path.join(DISTPATH, "FindMyTracker", "_internal", "*.dist-info", "direct_url.json")):
    os.remove(path)
