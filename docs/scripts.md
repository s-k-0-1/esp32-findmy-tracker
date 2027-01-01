# Script version

This is the older way to run the project, with PowerShell scripts and a page in your browser.
**Most people should use the [app](../README.md) instead.** The script version is for you if you want:

- the map on your **phone**, privately, through Tailscale
- location history saved **in the background** every 30 minutes

The app and the scripts keep separate data. To bring script tags into the app, use **Menu > Import tags from a folder**
and choose this project's folder.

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

<p align="center"><img src="setup-steps.svg" alt="Setup steps" width="100%"></p>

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

<p align="center"><img src="add-tag-demo.svg" alt="Add New Tag wizard" width="100%"></p>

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

## 6. Troubleshooting

See also the [README](../README.md#if-something-goes-wrong).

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

## 7. How it works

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
