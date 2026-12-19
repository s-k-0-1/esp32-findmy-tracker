# ESP32 Find My Tracker — a DIY AirTag on Windows

Turn a cheap **ESP32 board** into a tag that shows up through Apple's **Find My** network,
and see where it is on **your own map page**. Runs on **Windows only**. You don't need a Mac or Docker.

<p align="center"><img src="docs/how-it-works.svg" alt="How it works" width="100%"></p>

- 🛰️ **Works almost anywhere**: any passing iPhone reports your tag's location, encrypted.
- 🔒 **Private**: only your PC holds the key that can read the locations.
- 🗺️ **Your own map page** with history, CSV export and auto-refresh. Phone access is optional and private, through Tailscale.
- 🔌 **Double-click setup**: *Add New Tag* detects ESP32, ESP32-S3 or ESP32-C3 by itself.
- 💾 **Location history** is kept forever in a local SQLite file. Apple only keeps 7 days.

> Built on [macless-haystack](https://github.com/dchristl/macless-haystack) and
> [OpenHaystack](https://github.com/seemoo-lab/openhaystack). This repo adds a Windows-native
> server (no Docker), a map page, history, one-click tools and support for the original ESP32 and the ESP32-C3.

---

## Contents
1. [What you need](#1-what-you-need)
2. [Setup in 6 steps](#2-setup-in-6-steps)
3. [Make a tag](#3-make-a-tag-add-new-tag)
4. [View the map: PC and phone](#4-view-the-map)
5. [Everyday use](#5-everyday-use)
6. [Battery](#6-battery)
7. [Troubleshooting](#7-troubleshooting)
8. [How it works / files](#8-how-it-works)
9. [Legal and safety](#9-legal-and-safety)

---

## 1. What you need

| | |
|---|---|
| **PC** | Windows 10/11, x64 |
| **Software** | [Git](https://git-scm.com/download/win), [Python **3.12**](https://www.python.org/downloads/) (3.15 won't work), WSL Ubuntu (only once, to get Apple's CoreADI file) |
| **Apple ID** | Any Apple ID with 2-factor authentication. **Use a secondary one**, not your main account. |
| **Board** | ESP32, ESP32-S3 or ESP32-C3 (see the table below) + a USB data cable |
| **Optional** | LiPo battery + TP4056 charger module, [Tailscale](https://tailscale.com) for phone access |

| Board | Status |
|---|---|
| ESP32 (original: DevKit, WROOM, WROVER, NodeMCU-32S) | ✅ supported |
| ESP32-S3 (DevKitC, S3 Pro, S3 Mini, S3 Zero) | ✅ tested |
| ESP32-C3 (C3 Mini, C3 SuperMini, DevKitM) | 🧪 builds; not yet tested on real hardware |
| ESP32-S2, ESP32-C6/H2, ESP8266 ("NodeMCU" v2/v3) | ❌ no BLE or not built |

Quick install of the tools (PowerShell):
```powershell
winget install Git.Git Python.Python.3.12
wsl --install -d Ubuntu
```

---

## 2. Setup in 6 steps

<p align="center"><img src="docs/setup-steps.svg" alt="Setup steps" width="100%"></p>

```powershell
git clone https://github.com/s-k-0-1/esp32-findmy-tracker.git
cd esp32-findmy-tracker
```

**Step 1: install everything.** Double-click **`Setup.bat`**, or run:
```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```
It downloads macless-haystack (pinned version), applies the Windows patch, creates two Python
environments and makes `C:\mh_data\config.ini` with a random server password. You can run it again safely.

**Step 2: get Apple's CoreADI library** (once). It's Apple's file, so it isn't in this repo. The script
downloads iTunes 12.8.3 from Apple and pulls the library out inside WSL:
```bash
# in Ubuntu (WSL), once:
sudo apt-get install -y p7zip-full cpio curl
```
```powershell
.\tools\get-coreadi.ps1
```
The script checks the file's SHA-256 before it saves it.

**Step 3: sign in to Apple** (once):
```powershell
.\login-apple.ps1
```
Type your Apple ID, your password and the 6-digit code yourself. When you see `serving at 127.0.0.1:6176`, press
**Ctrl+C**. The login is saved in `C:\mh_data` and the tracker starts.
To switch to another Apple ID later: `.\login-apple.ps1 -Reset`.

**Step 4: make a tag.** See the next section.

**Step 5: open the map.** Double-click **`Start Tracker.bat`**, then go to <http://localhost:8780>.

**Step 6 (optional): phone access.** See [View the map](#4-view-the-map).

Extras:
```powershell
.\install-shortcuts.ps1      # Desktop icons: Start Tracker, Stop Tracker, Add New Tag
.\install-autostart.ps1      # start at Windows sign-in + save history every 30 min
```

---

## 3. Make a tag (Add New Tag)

<p align="center"><img src="docs/add-tag-demo.svg" alt="Add New Tag wizard" width="100%"></p>

1. Plug the board into USB.
2. Double-click **`Add New Tag.bat`**.
3. Pick the COM port, type a name (e.g. `bag`) and confirm with `y`.

The wizard **detects the chip** (ESP32 / S3 / C3), creates a new key pair in `keys\`, then erases
and flashes the firmware plus the key. The tag appears in the map's list right away. Its first
location usually comes within **30–60 minutes**, once an iPhone has passed by.

> ⚠️ **Back up the `keys\` folder** (e.g. to a USB stick). If you lose `<name>.keys`, the tag's
> locations can never be read again. Never share or upload this folder.

Without the wizard:
```powershell
.\new-tag.ps1 -Prefix bag                       # create the key (never overwrites an existing one)
.\flash-tag.ps1 -Port COM7 -Prefix bag -Erase   # detect the chip + flash
.\flash-tag.ps1 -Port COM7 -DetectOnly          # just show which chip is on COM7
```

**Re-flashing:** choose an existing name in the wizard; it keeps the same key.
Boards that use the chip's own USB (S3 Mini, C3 SuperMini) lose their COM port while the tag
firmware runs. To re-flash: **hold BOOT while plugging in USB**, flash, then press **RST**.

Prebuilt firmware is in `firmware\esp32`, `firmware\esp32s3` and `firmware\esp32c3`. To rebuild it, use
PlatformIO in `macless-haystack\firmware\ESP32`, for example `pio run -e esp32-c3-devkitm-1`.

---

## 4. View the map

<p align="center"><img src="docs/map-demo.svg" alt="Map page" width="100%"></p>

### Option A: on this PC (default)
Run **Start Tracker**, then open **<http://localhost:8780>**.
Log in as user **`me`**. The password is created on first start and saved in `web-login.ini`.

The page shows the latest position with its accuracy circle and the history path. You can pick
24 h / 3 d / 7 d / 30 d / 1 year / all, export to CSV, and it refreshes every 5 minutes.
The page and server listen **only on 127.0.0.1**, so other devices on your network can't reach them.

### Option B: on your phone, from anywhere (Tailscale, private)
1. Install [Tailscale](https://tailscale.com/download) on the PC **and** the phone, and sign in to both with the **same account**.
2. Run:
   ```powershell
   .\enable-phone-access.ps1
   ```
3. Open the `https://<your-pc>.<tailnet>.ts.net` address it prints, on your phone, with Tailscale connected.
   The login is the same as on the PC.

Only devices in **your** Tailscale account can open it. It is **not** on the public internet.
To turn it off: `.\enable-phone-access.ps1 -Off`. The PC must be on with the tracker running.

---

## 5. Everyday use

| To do this | Double-click | or run |
|---|---|---|
| Start the server and map | `Start Tracker.bat` | `.\start-tracker.ps1` |
| Stop everything | `Stop Tracker.bat` | `.\stop-tracker.ps1` |
| Add or re-flash a tag | `Add New Tag.bat` | `.\add-tag.ps1` |
| Latest location in the terminal | | `.venv\Scripts\python check-location.py` |
| Is my tag broadcasting? (PC Bluetooth) | | `.venv\Scripts\python ble-scan.py` |
| Board's serial log | | `.venv\Scripts\python serial-log.py COM5` |
| Start at sign-in / stop doing that | | `.\install-autostart.ps1` / `-Remove` |

Logs are in `logs\`. History is in `history.db` (SQLite) and grows every time the map refreshes,
or every 30 minutes with autostart. Apple only keeps reports for about 7 days, so history is the
only long-term record.

---

## 6. Battery

The firmware advertises for about 0.1 s and then deep-sleeps for 60 s, so the average current is very low.

```
LiPo 3.7 V ──► TP4056 (B+/B-)        TP4056 OUT+ ──► board 3V3 (through a low-dropout regulator)
                                                    or 5V/VIN pin (simplest; slightly less efficient)
              TP4056 OUT- ──► GND
```

- Boards with a power LED or a USB-serial chip use more power in sleep. Bare modules or C3/S3
  Mini boards last the longest.
- Charge through the TP4056's USB port. Use a battery with a protection circuit, or a TP4056 board that has DW01 protection.

---

## 7. Troubleshooting

| Problem | Fix |
|---|---|
| `Could not talk to a board on COMx` | Use a **data** USB cable. Hold BOOT while plugging in. Install the CH340/CP210x driver. |
| No COM port appears | Driver missing (CH340/CP210x), or a native-USB board running tag firmware (hold BOOT). |
| Map says *no reports yet* | Wait 30–60 min near iPhones. Check that the tag broadcasts with `ble-scan.py`. |
| `Account limit reached` at Apple sign-in | Sign in to that Apple ID once on an iPhone, a Mac or icloud.com, then `.\login-apple.ps1 -Reset`. |
| `HTTP 503` at Apple sign-in | Apple is rate-limiting. Wait a few hours and try **once**. |
| Server down / page shows a warning | `Stop Tracker` then `Start Tracker`. Look in `logs\server.err.log`. |
| `localhost` very slow | Use `http://127.0.0.1:8780` instead. |
| ESP-IDF build fails | Use Python 3.12, not 3.15. |

---

## 8. How it works

1. The tag broadcasts a fixed **public key** in an Apple Find My Bluetooth advertisement.
2. Any nearby iPhone encrypts its GPS position with that key and uploads it to Apple. Apple can't read it.
3. The local **Find My server** (`macless-haystack` endpoint, run natively under Python with
   Apple's CoreADI emulated through Unicorn) logs in as your Apple ID and fetches the encrypted reports.
4. `findmy_client.py` decrypts them with your **private key** (ECDH P-224 + AES-GCM).
5. `tracker_web.py` serves the map page and stores every report in `history.db`.

```
.
├── Add New Tag.bat / Start Tracker.bat / Stop Tracker.bat / Setup.bat   double-click tools
├── setup.ps1                 one-time install (clones + patches macless-haystack)
├── login-apple.ps1           Apple ID sign-in / -Reset to switch
├── add-tag.ps1               wizard behind "Add New Tag"
├── new-tag.ps1               create a key safely (keys\)
├── flash-tag.ps1             detect ESP32/S3/C3 + flash firmware and key
├── start-tracker.ps1 / stop-tracker.ps1
├── enable-phone-access.ps1   Tailscale serve on/off
├── install-shortcuts.ps1 / install-autostart.ps1
├── tracker_web.py  web/index.html          map page (127.0.0.1:8780, login)
├── findmy_client.py  history.py  collect.py  check-location.py
├── ble-scan.py  serial-log.py              hardware checks
├── firmware/{esp32,esp32s3,esp32c3}/       prebuilt firmware (no keys inside)
├── patches/macless-haystack-windows.patch  Windows fix + ESP32-C3 build target
├── tools/get-coreadi.ps1 (+ helpers)       fetch Apple's CoreADI
└── requirements.txt
```

---

## 9. Legal and safety

- **Personal use only.** Track your **own** things: bags, bikes, keys, luggage.
  **Never track a person without their consent.** That is illegal in most countries.
- iPhones may show an *"Unknown accessory"* warning to people near the tag. That is how anti-stalking
  protection is meant to work.
- This project is not affiliated with or endorsed by Apple. "Find My", "AirTag" and "iPhone" are Apple
  trademarks. Use of the Find My network may be against Apple's terms. **Use at your own risk**, and
  with a secondary Apple ID.
- Don't sell devices built from this. It isn't certified hardware, and running a service that holds other people's
  Apple logins brings serious legal and security problems.

## Credits

This project builds on and adapts the following projects. Thanks to their authors and contributors.

- [macless-haystack](https://github.com/dchristl/macless-haystack) by dchristl
  - Find My server (endpoint), ESP32 firmware and key generation. This repo runs them natively on Windows, adds a small patch and adds an ESP32-C3 build target.
- [OpenHaystack](https://github.com/seemoo-lab/openhaystack) by SEEMOO Lab, TU Darmstadt
  - The original research and firmware for custom Find My tags.
- [Biemster's FindMy](https://github.com/biemster/FindMy)
  - Find My cryptography and report handling.
- [Positive Security's Find You](https://github.com/positive-security/find-you)
  - ESP32 firmware work, used inside macless-haystack's firmware.
- [Leaflet](https://leafletjs.com) and [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors
  - Map display and map tiles.
- [Tailscale](https://tailscale.com)
  - Optional private phone access.

## Contributing

Pull requests are welcome. For bigger changes, please open an issue first to discuss what you'd like to change.
Tested boards are especially helpful, for example a report that an ESP32-C3 works.

## License

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)

[AGPL-3.0](LICENSE), the same as [macless-haystack](https://github.com/dchristl/macless-haystack), which this
project builds on and patches.

## Disclaimer

This repository is for **personal, educational and research purposes only**. You are responsible for how you use this code.

The authors take **no responsibility or liability** for how you choose to use any of the code, firmware or tools
in this repository. By using any of these files, you agree that you use them **at your own risk**.
This project is not affiliated with, authorized or endorsed by Apple Inc.
