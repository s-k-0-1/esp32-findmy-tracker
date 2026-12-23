"""Apple side: sign in, log out, and fetch the encrypted location reports.

Uses os-findmy-e's emulated Mac (shipped with macless-haystack), run in a helper process.
The Apple password is handed to that process and is never written to disk or logged.
"""
import json, os, shutil, subprocess, threading, time

import requests

import store
from store_paths import start_worker

COREADI = os.path.join(store.APPLE, "CoreADI.x86_64")
IDENTITY = os.path.join(store.APPLE, "macos-adi")
AUTH = os.path.join(store.APPLE, "auth_adi.json")
USER_AGENT = "akd/1.0 CFNetwork/1404.0.5 Darwin/22.3.0"
CLIENT_INFO = ("<MacBookPro13,2> <Mac OS X;13.1;22C65> <com.apple.AuthKit/1 (com.apple.akd/1.0)>")
FETCH_URL = "https://gateway.icloud.com/acsnservice/fetch"

_headers, _headers_window, _lock = None, None, threading.Lock()


class SignInNeeded(Exception):
    pass


def signed_in():
    return bool(store.read_json(AUTH).get("searchPartyToken"))


def _mask(email):
    name, _, domain = email.partition("@")
    return f"{name[:2]}***@{domain}" if domain else f"{email[:2]}***"


def _run(*args):
    p = start_worker(*args, env={"COREADI_PATH": COREADI})
    try:
        out = p.communicate(timeout=120)[0].decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        p.kill()
        raise RuntimeError("Apple did not answer in time. Please try again.")
    if p.returncode:
        raise RuntimeError((out.strip().splitlines() or ["The Apple helper failed"])[-1])
    return out


def _request_headers():
    """One-time codes that identify the emulated Mac; Apple accepts them for about 30 seconds."""
    global _headers, _headers_window
    with _lock:
        window = int(time.time()) // 30
        if _headers is None or _headers_window != window:
            out = _run("mac_anisette.py", "headers", "--state", IDENTITY)
            _headers = json.loads(out[out.index("{"):])
            _headers.update({"X-MMe-Client-Info": CLIENT_INFO, "User-Agent": USER_AGENT})
            _headers_window = window
        return dict(_headers)


def fetch(hashed_keys):
    """Raw encrypted reports of the last ~7 days for all given tags, in a single request."""
    auth = store.read_json(AUTH)
    if not auth.get("searchPartyToken"):
        raise SignInNeeded("Please sign in.")
    r = requests.post(FETCH_URL, auth=(auth["dsid"], auth["searchPartyToken"]),
                      headers=_request_headers(), timeout=(10, 60),
                      json={"search": [{"startDate": 1, "ids": list(hashed_keys)}]})
    if r.status_code == 401:
        raise SignInNeeded("Apple has ended this login. Please sign in again.")
    r.raise_for_status()
    return r.json().get("results", [])


def sign_out():
    """Forget the Apple login. Tags, keys, history and the CoreADI library stay."""
    for path in (AUTH, os.path.join(store.APPLE, "session.json")):
        if os.path.exists(path):
            os.remove(path)
    shutil.rmtree(os.path.join(store.APPLE, "auth-state"), ignore_errors=True)
    settings = store.read_json(store.SETTINGS)
    settings.pop("account", None)
    store.write_json(store.SETTINGS, settings)


def _friendly(output):
    low = output.lower()
    if "account limit" in low:
        return ("Apple says this account has reached a limit. Sign in to it once at icloud.com or on an "
                "iPhone, then try again here.")
    if "503" in low:
        return "Apple is limiting sign-ins right now. Wait a few hours, then try once."
    if "invalidcredentials" in low or "-22406" in low or "password" in low and "incorrect" in low:
        return "Apple did not accept that Apple ID or password."
    if "unauthorized" in low:
        return "Apple did not accept that code. Please sign in again for a new one."
    if "434" in low or "not accepted" in low:
        return "Apple did not accept this computer's identity. Please try again."
    stopped = [x for x in output.splitlines() if x.startswith("Authentication stopped:")]
    if stopped:
        return "Sign-in failed: " + stopped[-1].split(":", 1)[1].strip()
    return "Sign-in failed. Check the code and your internet connection, then try again."


class SignIn:
    """One sign-in attempt. `state`: working -> need_code -> working -> done | failed."""

    def __init__(self, email, password, sms=False):
        self.state, self.message, self.process = "working", "Contacting Apple...", None
        threading.Thread(target=self._run, args=(email, password, sms), daemon=True).start()

    def _run(self, email, password, sms):
        try:
            if not os.path.exists(os.path.join(IDENTITY, "identity.json")):
                self.message = "Preparing this computer..."
                os.makedirs(IDENTITY, exist_ok=True)
                _run("mac_anisette.py", "provision", "--state", IDENTITY)
            session = os.path.join(store.APPLE, "session.json")
            if os.path.exists(session):
                os.remove(session)
            state_dir = os.path.join(store.APPLE, "auth-state")
            os.makedirs(state_dir, exist_ok=True)
            self.message = "Signing in..."
            self.process = start_worker(
                "auth_probe.py", "--macadi", IDENTITY, "--state-dir", state_dir, "--auto-resync",
                "--consistent-user-agent", "--client-info", CLIENT_INFO,
                *(["--sms", "0"] if sms else []), "--save-session", session,
                env={"COREADI_PATH": COREADI, "APPLE_ID": email, "APPLE_PASSWORD": password})
            del password
            output = ""
            while chunk := os.read(self.process.stdout.fileno(), 4096):
                output += chunk.decode("utf-8", "replace")
                if output.rstrip().endswith("code:") and self.state != "need_code":
                    self.message = ("Type the code Apple sent by SMS." if sms else
                                    "Tap Allow on your Apple device, then type the code here.")
                    self.state = "need_code"
                    output += "\n"
            self.process.wait()
            result = store.read_json(session)
            if self.process.returncode or not result.get("searchPartyToken"):
                self.message, self.state = _friendly(output), "failed"
                return
            store.write_json(AUTH, {"dsid": result["dsid"], "searchPartyToken": result["searchPartyToken"]})
            os.remove(session)
            store.write_json(store.SETTINGS, {**store.read_json(store.SETTINGS), "account": _mask(email)})
            self.message, self.state = "Signed in", "done"
        except Exception as e:
            self.message, self.state = _friendly(str(e)) if "503" in str(e) else str(e), "failed"

    def submit_code(self, code):
        if self.state == "need_code":
            self.message, self.state = "Checking the code...", "working"
            self.process.stdin.write((code + "\n").encode())
            self.process.stdin.flush()

    def cancel(self):
        if self.process and self.process.poll() is None:
            self.process.kill()
