"""Scan with this PC's Bluetooth for your tags' Find My broadcasts.
Usage: .venv\\Scripts\\python ble-scan.py [seconds]
Each tag wakes about once a minute, so scan for 70+ seconds.
"""
import asyncio, base64, glob, os, sys
from bleak import BleakScanner

secs = float(sys.argv[1]) if len(sys.argv) > 1 else 75
keys_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "keys")

# Expected BLE address of each tag: first 6 bytes of its advertisement key, top 2 bits set.
expected = {}
for path in glob.glob(os.path.join(keys_dir, "*.keys")):
    tag = os.path.basename(path)[:-5]
    for line in open(path):
        if line.startswith("Advertisement key:"):
            k = base64.b64decode(line.split(":", 1)[1].strip())
            addr = bytes([k[0] | 0xC0]) + k[1:6]
            expected[addr.hex(":").upper()] = tag

seen = {}

def on_adv(dev, adv):
    apple = adv.manufacturer_data.get(0x004C)
    if apple and apple[:1] == b"\x12":  # Find My "offline finding" payload
        addr = dev.address.upper()
        tag = expected.get(addr, "someone else's Find My device")
        if addr not in seen:
            print(f"found {addr}  ->  {tag}  (RSSI {adv.rssi} dBm)", flush=True)
        seen[addr] = tag

async def main():
    print("Looking for: " + ", ".join(f"{t} = {a}" for a, t in expected.items()))
    async with BleakScanner(on_adv):
        await asyncio.sleep(secs)
    mine = sorted(set(t for t in seen.values() if t in expected.values()))
    print("Your tags heard: " + (", ".join(mine) if mine else "none"))

asyncio.run(main())
