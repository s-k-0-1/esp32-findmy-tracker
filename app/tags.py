"""Tags: create keys, find boards, flash them, and read their locations."""
import base64, hashlib, os, re, threading

from cryptography.hazmat.primitives.asymmetric import ec
from serial.tools import list_ports

import apple, store
from store import findmy_client, history
from store_paths import FIRMWARE, start_worker

NAME = re.compile(r"[A-Za-z0-9_-]{1,32}")
# chip -> (esptool name, bootloader offset, label)
CHIPS = {"esp32": ("esp32", "0x1000", "ESP32"), "esp32s3": ("esp32s3", "0x0", "ESP32-S3"),
         "esp32c3": ("esp32c3", "0x0", "ESP32-C3")}


def create_key(name):
    """Make a new key pair. Refuses to touch an existing tag."""
    if not NAME.fullmatch(name):
        raise ValueError("Use only letters, numbers, - and _ in the name (up to 32).")
    path = os.path.join(store.KEYS, name)
    while True:
        key = ec.generate_private_key(ec.SECP224R1())
        private = key.private_numbers().private_value.to_bytes(28, "big")
        public = key.public_key().public_numbers().x.to_bytes(28, "big")
        hashed = base64.b64encode(hashlib.sha256(public).digest()).decode()
        if "/" not in hashed[:7]:  # same rule as macless-haystack
            break
    with open(path + ".keys", "x") as f:  # "x": fails if the tag exists
        f.write(f"Private key: {base64.b64encode(private).decode()}\n"
                f"Advertisement key: {base64.b64encode(public).decode()}\n"
                f"Hashed adv key: {hashed}\n")
    with open(path + "_keyfile", "wb") as f:
        f.write(b"\x01" + public)


def ports():
    return [{"port": p.device, "name": p.description} for p in sorted(list_ports.comports())
            if "BTHENUM" not in (p.hwid or "")]


def _chip(type_name):
    m = re.match(r"ESP32(?:-(S3|C3|S2|C2|C5|C6|C61|H2|P4))?\b", type_name)
    if not m or m[1] not in (None, "S3", "C3"):
        return None
    return "esp32" + (m[1] or "").lower()


class Flash:
    """Turn the board on `port` into the tag `name`. `state`: working -> done | failed."""

    def __init__(self, port, name):
        self.state, self.message, self.percent = "working", "Looking at the board...", 0
        threading.Thread(target=self._run, args=(port, name), daemon=True).start()

    def _esptool(self, *args):
        p, output = start_worker("esptool", *args), ""
        while chunk := os.read(p.stdout.fileno(), 4096):
            output += chunk.decode("utf-8", "replace")
            done = re.findall(r"([\d.]+)\s?%", output[-300:])
            if done:
                self.percent = int(float(done[-1]))
        return p.wait(), output

    def _run(self, port, name):
        try:
            code, out = self._esptool("--port", port, "flash-id")
            if code:
                raise RuntimeError(f"No answer from the board on {port}. Use a USB data cable, or hold BOOT "
                                   "while plugging the board in, then try again.")
            found = re.search(r"(?:Chip type|Chip is|Detected chip type):?\s*(.+)", out)
            kind = found[1].strip() if found else "unknown"
            chip = _chip(kind)
            if not chip:
                raise RuntimeError(f"This board is '{kind}'. Supported: ESP32, ESP32-S3 and ESP32-C3.")
            if name not in findmy_client.list_tags():
                create_key(name)
            tool, boot, label = CHIPS[chip]
            fw = os.path.join(FIRMWARE, chip)
            self.message = f"Found {label}. Erasing..."
            if self._esptool("--chip", tool, "--port", port, "erase-flash")[0]:
                raise RuntimeError("Erasing the board failed. Unplug it, plug it in again and retry.")
            self.message, self.percent = f"Found {label}. Writing...", 0
            if self._esptool("--chip", tool, "--port", port, "--baud", "460800", "write-flash",
                             boot, os.path.join(fw, "bootloader.bin"),
                             "0x8000", os.path.join(fw, "partitions.bin"),
                             "0x10000", os.path.join(fw, "firmware.bin"),
                             "0x110000", os.path.join(store.KEYS, name + "_keyfile"))[0]:
                raise RuntimeError("Writing failed. Unplug the board, plug it in again and retry "
                                   "with the same name.")
            self.message, self.state = (f"'{name}' is ready. If the board does not start, press RST. The first "
                                        "location usually takes 30-60 minutes."), "done"
        except Exception as e:
            self.message, self.state = str(e), "failed"


def update():
    """Fetch new reports for every tag and save them. Returns how many were new."""
    names = findmy_client.list_tags()
    if not names:
        return 0
    keys = {}
    for name in names:
        private, hashed = findmy_client._load_keys(name)
        keys[hashed] = (name, private)
    points = {name: [] for name in names}
    for entry in apple.fetch(keys):
        if entry.get("id") in keys:
            name, private = keys[entry["id"]]
            try:
                points[name].append(findmy_client._decrypt(private, entry["payload"]))
            except Exception:
                continue  # skip a report that fails to decrypt
    return sum(history.save(name, found) for name, found in points.items())
