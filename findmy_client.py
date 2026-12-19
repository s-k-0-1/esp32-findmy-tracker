"""Fetch and decrypt Find My reports for your own tags via the local macless-haystack server.
The private keys stay on this PC; the server and Apple only see the hashed key.
"""
import base64, configparser, glob, hashlib, json, os, urllib.request
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = os.path.dirname(os.path.abspath(__file__))
KEYS_DIR = os.path.join(ROOT, "keys")
SERVER = os.environ.get("MH_SERVER", "http://127.0.0.1:6176")
CONFIG = os.environ.get("MH_CONFIG", r"C:\mh_data\config.ini")


def list_tags():
    return sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(KEYS_DIR, "*.keys")))


def _load_keys(tag):
    if tag not in list_tags():
        raise ValueError(f"unknown tag '{tag}'")
    keys = {}
    with open(os.path.join(KEYS_DIR, f"{tag}.keys")) as f:
        for line in f:
            if ":" in line:
                k, v = line.split(":", 1)
                keys[k.strip()] = v.strip()
    priv_int = int.from_bytes(base64.b64decode(keys["Private key"]), "big")
    return ec.derive_private_key(priv_int, ec.SECP224R1()), keys["Hashed adv key"]


def _auth_header():
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read(CONFIG)
    user = os.environ.get("MH_USER", cfg.get("Settings", "endpoint_user", fallback=""))
    pw = os.environ.get("MH_PASS", cfg.get("Settings", "endpoint_pass", fallback=""))
    if not (user or pw):
        return {}
    return {"Authorization": "Basic " + base64.b64encode(f"{user}:{pw}".encode()).decode()}


def _decrypt(priv, payload_b64):
    data = base64.b64decode(payload_b64)
    if len(data) > 88:  # newer report format has an extra byte at index 4
        data = data[:4] + data[5:]
    ts = int.from_bytes(data[0:4], "big") + 978307200
    eph_bytes = data[5:62]
    eph = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP224R1(), eph_bytes)
    shared = priv.exchange(ec.ECDH(), eph)
    kdf = hashlib.sha256(shared + b"\x00\x00\x00\x01" + eph_bytes).digest()
    plain = AESGCM(kdf[:16]).decrypt(kdf[16:], data[62:72] + data[72:], None)
    return {
        "time": ts,
        "lat": int.from_bytes(plain[0:4], "big", signed=True) / 1e7,
        "lon": int.from_bytes(plain[4:8], "big", signed=True) / 1e7,
        "accuracy": plain[8],
    }


def get_locations(tag, days=7):
    """Newest-first list of {time, lat, lon, accuracy} for a tag."""
    priv, hashed = _load_keys(tag)
    body = json.dumps({"ids": [hashed], "days": int(days)}).encode()
    headers = {"Content-Type": "application/json", **_auth_header()}
    req = urllib.request.Request(SERVER, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=90) as r:
        results = json.load(r).get("results", [])
    points, seen = [], set()
    for entry in results:
        try:
            p = _decrypt(priv, entry["payload"])
        except Exception:
            continue  # skip a report that fails to decrypt
        key = (p["time"], p["lat"], p["lon"])
        if key not in seen:
            seen.add(key)
            points.append(p)
    points.sort(key=lambda p: p["time"], reverse=True)
    return points
