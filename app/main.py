"""FindMy Tracker: one window for sign-in, making tags and the map.
Closing the window ends the whole program; nothing keeps running in the background.
"""
import csv, ctypes, os, sys, threading
from datetime import datetime

import webview

import apple, coreadi, store, tags
from store_paths import UI

TITLE = "FindMy Tracker"


class Api:
    """Called from ui/index.html as window.pywebview.api.<name>()."""

    def __init__(self):
        self._window = self._sign_in = self._flash = None
        self._setup = {"state": "idle", "message": "", "percent": 0}

    # ---- first start ----
    def status(self):
        return {"ready": os.path.isfile(apple.COREADI), "signed_in": apple.signed_in(),
                "account": store.read_json(store.SETTINGS).get("account", ""),
                "tags": store.findmy_client.list_tags(), "folder": store.DATA}

    def start_setup(self):
        if self._setup["state"] == "working":
            return
        self._setup = {"state": "working", "message": "Starting...", "percent": 0}

        def run():
            try:
                coreadi.install(apple.COREADI, lambda text, percent: self._setup.update(
                    message=text, percent=percent))
                self._setup["state"] = "done"
            except Exception as e:
                self._setup.update(state="failed", message=str(e))
        threading.Thread(target=run, daemon=True).start()

    def setup_status(self):
        return self._setup

    # ---- Apple account ----
    def sign_in(self, email, password, sms):
        self.cancel_sign_in()
        self._sign_in = apple.SignIn(email.strip(), password, bool(sms))

    def submit_code(self, code):
        self._sign_in.submit_code("".join(c for c in code if c.isdigit()))

    def sign_in_status(self):
        return {"state": self._sign_in.state, "message": self._sign_in.message}

    def cancel_sign_in(self):
        if self._sign_in:
            self._sign_in.cancel()

    def sign_out(self):
        apple.sign_out()

    # ---- tags ----
    def ports(self):
        return tags.ports()

    def make_tag(self, port, name):
        if not tags.NAME.fullmatch(name):
            return "Use only letters, numbers, - and _ in the name (up to 32)."
        if self._flash and self._flash.state == "working":
            return "A board is already being written."
        self._flash = tags.Flash(port, name)

    def flash_status(self):
        return {"state": self._flash.state, "message": self._flash.message, "percent": self._flash.percent}

    # ---- map ----
    def update(self):
        try:
            return {"new": tags.update()}
        except apple.SignInNeeded as e:
            apple.sign_out()
            return {"sign_in": str(e)}
        except Exception as e:
            print(f"update failed: {type(e).__name__}: {e}", file=sys.stderr)
            return {"warning": "Could not reach Apple. Showing saved history."}

    def points(self, tag, days):
        return store.history.load(tag, None if days == "all" else int(days))

    def export_csv(self, tag, days):
        path = self._window.create_file_dialog(webview.FileDialog.SAVE, file_types=("CSV file (*.csv)",),
                                               save_filename=f"{tag}-history-{datetime.now():%Y%m%d}.csv")
        if not path:
            return None
        path = path if isinstance(path, str) else path[0]
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["time_local", "unix_time", "latitude", "longitude", "accuracy_m"])
            for p in reversed(self.points(tag, days)):
                w.writerow([datetime.fromtimestamp(p["time"]).strftime("%Y-%m-%d %H:%M:%S"),
                            p["time"], p["lat"], p["lon"], p["accuracy"]])
        return path

    # ---- data folder ----
    def import_old(self):
        folder = self._window.create_file_dialog(webview.FileDialog.FOLDER)
        if not folder:
            return None
        try:
            return store.import_folder(folder if isinstance(folder, str) else folder[0])
        except Exception as e:
            return {"error": f"Import failed: {e}"}

    def open_folder(self):
        os.startfile(store.DATA)

    def _closing(self):
        if self._flash and self._flash.state == "working":
            return self._window.create_confirmation_dialog(
                TITLE, "A board is still being written. Closing now leaves it unfinished. Close anyway?")
        return True


def already_running():
    """True if the app is open already; brings that window to the front."""
    kernel, user = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.windll.user32
    kernel.CreateMutexW(None, False, "Local\\FindMyTrackerApp" + os.environ.get("FINDMY_DATA", "").replace("\\", "/"))
    if ctypes.get_last_error() != 183:  # ERROR_ALREADY_EXISTS
        return False
    window = user.FindWindowW(None, TITLE)
    if window:
        user.ShowWindow(window, 9)
        user.SetForegroundWindow(window)
    return True


def main():
    if already_running():
        return
    store.prepare()
    if sys.stderr is None or store.FROZEN:  # installed app: no console, so keep a small log
        sys.stdout = sys.stderr = open(os.path.join(store.DATA, "app.log"), "w", buffering=1, encoding="utf-8")
    api = Api()
    api._window = window = webview.create_window(TITLE, UI, js_api=api, width=1180, height=760,
                                                 min_size=(760, 520), background_color="#0f1115")
    window.events.closing += api._closing
    webview.start(private_mode=True, debug="--debug" in sys.argv)
    api.cancel_sign_in()
    os._exit(0)  # also ends any thread that is still waiting for the network


if __name__ == "__main__":
    main()
